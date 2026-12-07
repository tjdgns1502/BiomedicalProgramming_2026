"""Simple scVI in Pyro (model + guide + SVI), mirroring the author repo's TF scVI.

Generative model (paper p.8):  z ~ N(0, I);  log l ~ N(l_mu, l_var) (empirical, train set);
rho = softmax(f_w(z));  x ~ ZINB(mean = l * rho, inverse dispersion theta_g, gate logits f_h(z)).
Guide (paper p.9): mean-field q(z|x) q(log l|x), Gaussian, encoders on log(1 + x).
Repo conventions (author_repo scVI.py / helper.py):
  dense() = dropout on the layer INPUT -> Linear (truncated-normal sd 0.01) -> BatchNorm -> ReLU;
  decoder has no dropout; loss = mean over the minibatch of recon + kl_scale * KL_z + KL_l.
"""
import math

import numpy as np
import pyro
import pyro.distributions as dist
import torch
import torch.nn as nn
from pyro import poutine
from pyro.infer import SVI, TraceMeanField_ELBO
from pyro.optim import Adam


def tf_trunc_init(m):
    if isinstance(m, nn.Linear):
        nn.init.trunc_normal_(m.weight, std=0.01, a=-0.02, b=0.02)  # TF truncated_normal cuts at 2 sd
        nn.init.zeros_(m.bias)


class Dense(nn.Module):
    def __init__(self, n_in, n_out, p_drop=0.0, bn=False, relu=False):
        super().__init__()
        self.drop = nn.Dropout(p_drop) if p_drop > 0 else nn.Identity()
        self.lin = nn.Linear(n_in, n_out)
        # TF batch_normalization defaults: momentum 0.99 (torch 0.01), eps 1e-3
        self.bn = nn.BatchNorm1d(n_out, momentum=0.01, eps=1e-3) if bn else nn.Identity()
        self.relu = relu

    def forward(self, x):
        h = self.bn(self.lin(self.drop(x)))
        return torch.relu(h) if self.relu else h


class Encoder(nn.Module):
    """log(1+x) -> hidden layers -> (mean, variance) of a Gaussian of size n_out."""

    def __init__(self, n_in, n_out, n_hidden, n_layers, p_drop):
        super().__init__()
        dims = [n_in] + [n_hidden] * n_layers
        self.hidden = nn.Sequential(*[Dense(dims[i], dims[i + 1], p_drop, bn=True, relu=True)
                                      for i in range(n_layers)])
        self.mean = Dense(n_hidden, n_out)
        self.logvar = Dense(n_hidden, n_out)

    def forward(self, x):
        h = self.hidden(torch.log1p(x))
        return self.mean(h), torch.exp(self.logvar(h))


class Decoder(nn.Module):
    """z -> hidden layers -> (rho = softmax scale, gate logits); no dropout (repo)."""

    def __init__(self, n_latent, n_genes, n_hidden, n_layers):
        super().__init__()
        dims = [n_latent] + [n_hidden] * n_layers
        self.hidden = nn.Sequential(*[Dense(dims[i], dims[i + 1], 0.0, bn=True, relu=True)
                                      for i in range(n_layers)])
        self.scale = Dense(n_hidden, n_genes)
        self.gate = Dense(n_hidden, n_genes)

    def forward(self, z):
        h = self.hidden(z)
        return torch.softmax(self.scale(h), dim=-1), self.gate(h)


def zinb(mu, theta, gate_logits):
    # NB(total_count=theta, logits=log mu - log theta) has mean mu.
    # validate_args=False: Pyro derives probs = sigmoid(logits), which rounds to 1.0 in float32
    # for logits > ~16 and fails the support check; log_prob itself uses logsigmoid and is finite.
    nb_logits = torch.log(mu + 1e-8) - torch.log(theta + 1e-8)
    return dist.ZeroInflatedNegativeBinomial(total_count=theta, logits=nb_logits,
                                             gate_logits=gate_logits, validate_args=False)


class PyroSCVI(nn.Module):
    def __init__(self, n_genes, n_latent=10, n_hidden=128, n_layers=1, p_drop=0.1):
        super().__init__()
        self.n_genes, self.n_latent = n_genes, n_latent
        self.enc_z = Encoder(n_genes, n_latent, n_hidden, n_layers, p_drop)
        self.enc_l = Encoder(n_genes, 1, n_hidden, n_layers, p_drop)
        self.dec = Decoder(n_latent, n_genes, n_hidden, n_layers)
        self.apply(tf_trunc_init)

    # ---- Pyro model / guide -------------------------------------------------
    def model(self, x, l_mu, l_var, kl_scale=1.0):
        pyro.module("scvi", self)
        log_theta = pyro.param("log_theta", torch.randn(self.n_genes))  # repo scVI.py:433 px_r ~ random_normal (sd 1)
        B = x.shape[0]
        with poutine.scale(scale=1.0 / B), pyro.plate("cells", B):
            with poutine.scale(scale=kl_scale):
                z = pyro.sample("z", dist.Normal(torch.zeros(B, self.n_latent), 1.0).to_event(1))
            log_l = pyro.sample("log_l", dist.Normal(l_mu.expand(B, 1), l_var.sqrt().expand(B, 1)).to_event(1))
            rho, gate = self.dec(z)
            mu = torch.exp(log_l) * rho
            pyro.sample("x", zinb(mu, torch.exp(log_theta), gate).to_event(1), obs=x)

    def guide(self, x, l_mu, l_var, kl_scale=1.0):
        pyro.module("scvi", self)
        B = x.shape[0]
        with poutine.scale(scale=1.0 / B), pyro.plate("cells", B):
            z_loc, z_var = self.enc_z(x)
            with poutine.scale(scale=kl_scale):
                pyro.sample("z", dist.Normal(z_loc, z_var.sqrt()).to_event(1))
            l_loc, l_var_q = self.enc_l(x)
            pyro.sample("log_l", dist.Normal(l_loc, l_var_q.sqrt()).to_event(1))

    # ---- evaluation (plain torch, no Pyro state) ---------------------------
    @torch.no_grad()
    def sample_px(self, x):
        """One reparametrised draw, as the repo's model.z / model.px_rate tensors."""
        z_loc, z_var = self.enc_z(x)
        l_loc, l_var_q = self.enc_l(x)
        z = z_loc + z_var.sqrt() * torch.randn_like(z_loc)
        log_l = l_loc + l_var_q.sqrt() * torch.randn_like(l_loc)
        rho, gate = self.dec(z)
        return dict(z_loc=z_loc, z_var=z_var, l_loc=l_loc, l_var_q=l_var_q, z=z, log_l=log_l,
                    rho=rho, gate=gate, px_rate=torch.exp(log_l) * rho)

    @torch.no_grad()
    def elbo_terms(self, x, l_mu, l_var, n_samples=1):
        """Per-cell reconstruction NLL, KL_z, KL_l (reconstruction averaged over n_samples draws)."""
        theta = torch.exp(pyro.param("log_theta"))
        rec = torch.zeros(x.shape[0])
        for _ in range(n_samples):
            s = self.sample_px(x)
            rec += -zinb(s["px_rate"], theta, s["gate"]).log_prob(x).sum(-1)
        rec /= n_samples
        z_loc, z_var, l_loc, l_var_q = s["z_loc"], s["z_var"], s["l_loc"], s["l_var_q"]
        kl_z = 0.5 * (z_var + z_loc ** 2 - 1.0 - torch.log(z_var)).sum(-1)
        kl_l = 0.5 * (torch.log(l_var / l_var_q) + (l_var_q + (l_loc - l_mu) ** 2) / l_var - 1.0).sum(-1)
        return rec, kl_z, kl_l

    @torch.no_grad()
    def marginal_ll(self, x, l_mu, l_var, n_samples=100):
        """Importance-sampled log p(x) per cell with q as proposal (extra analysis)."""
        log_theta = pyro.param("log_theta")
        z_loc, z_var = self.enc_z(x)
        l_loc, l_var_q = self.enc_l(x)
        ws = []
        for _ in range(n_samples):
            z = z_loc + z_var.sqrt() * torch.randn_like(z_loc)
            log_l = l_loc + l_var_q.sqrt() * torch.randn_like(l_loc)
            rho, gate = self.dec(z)
            lp_x = zinb(torch.exp(log_l) * rho, torch.exp(log_theta), gate).log_prob(x).sum(-1)
            lp_z = dist.Normal(0.0, 1.0).log_prob(z).sum(-1)
            lq_z = dist.Normal(z_loc, z_var.sqrt()).log_prob(z).sum(-1)
            lp_l = dist.Normal(l_mu, l_var.sqrt()).log_prob(log_l).sum(-1)
            lq_l = dist.Normal(l_loc, l_var_q.sqrt()).log_prob(log_l).sum(-1)
            ws.append(lp_x + lp_z - lq_z + lp_l - lq_l)
        ws = torch.stack(ws)
        return torch.logsumexp(ws, 0) - math.log(n_samples)


def make_svi(net, lr, eps):
    pyro.clear_param_store()
    return SVI(net.model, net.guide, Adam({"lr": lr, "eps": eps}), loss=TraceMeanField_ELBO())


def set_seed(seed):
    np.random.seed(seed)
    torch.manual_seed(seed)
    pyro.set_rng_seed(seed)
