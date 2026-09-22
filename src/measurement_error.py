"""Measurement-error-corrected conditional-independence test for binary nodes.

Purpose
-------
Constraint-based causal discovery (PC/FCI) deletes edges using conditional-
independence (CI) tests. When the variables are *detected* (classifier outputs)
  rather than observed, each binary node is a noisy reading of a latent binary
construct through a 2x2 confusion matrix. Two things then go wrong (both shown
  empirically in the preliminary scalar analysis):

  * ENDPOINT noise on the tested pair attenuates the marginal dependence, so the
    naive test loses power and MISSES true edges (this is the (2a-1)^4 law).
  * CONDITIONER noise (a mismeasured mediator/collider in the conditioning set)
    fails to d-separate, so the naive test SEES a dependence that is not there and
    ADDS a spurious edge.

This module corrects both by moment reconstruction: the observed joint probability
tensor is the latent tensor with each mode multiplied by that node's confusion
matrix M_i, so multiplying each mode by inv(M_i) reconstructs an unbiased estimate
of the latent joint distribution, on which the CI statistic is computed.

The catch: inv(M_i) inflates the sampling variance of the reconstructed
cell counts, so 2*n*CMI_corrected is NOT chi-square under the null and the naive
threshold produces massive false positives. The fix is an *effective sample size*
        n_eff = n * prod_{i in test} J_i^2 ,     J_i = sens_i + spec_i - 1
taken over ALL corrected modes (the tested pair AND the conditioning set), which
discounts n by exactly the per-node attenuation factor (the Youden index
J; for a symmetric flip e it equals 1-2e = 2a-1, recovering the (2a-1)^4 law for a
tested pair). G2_eff = 2*n_eff*CMI_corrected recovers a valid chi-square reference.
This is the honest ceiling: correction buys UNBIASEDNESS (right skeleton, no
spurious edges) but never manufactures information -- the attenuation reappears as
the n_eff discount.

Channels are given as (sensitivity, specificity) pairs; a symmetric flip e is
(1-e, 1-e). All functions operate on binary integer arrays.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import chi2


def confusion(sens: float, spec: float) -> np.ndarray:
    """2x2 confusion matrix; columns = latent state {0,1}, rows = observed {0,1}.

    M[o, t] = P(observed = o | latent = t).
    Symmetric bit-flip with error e is confusion(1-e, 1-e); its ROC area is 1-e.
    """
    return np.array([[spec, 1.0 - sens],
                     [1.0 - spec, sens]], dtype=float)


def joint_tensor(cols) -> np.ndarray:
    """Empirical joint probability tensor over a list of binary columns."""
    k = len(cols)
    idx = np.zeros(len(cols[0]), dtype=int)
    for c in cols:
        idx = idx * 2 + np.asarray(c, dtype=int)
    tab = np.bincount(idx, minlength=2 ** k).astype(float)
    return (tab / tab.sum()).reshape([2] * k)


def reconstruct_latent(tensor: np.ndarray, mats) -> np.ndarray:
    """Multiply each mode of the observed tensor by inv(M_i) -> latent estimate."""
    out = tensor.copy()
    for axis, M in enumerate(mats):
        Minv = np.linalg.inv(M)
        out = np.moveaxis(np.tensordot(Minv, out, axes=([1], [axis])), 0, axis)
    return out


def _cmi_nats(tensor: np.ndarray) -> float:
    """I(axis0 ; axis1 | remaining axes) in nats from a joint tensor."""
    t = np.clip(tensor, 0.0, None)
    s = t.sum()
    if s <= 0:
        return 0.0
    t = t / s
    k = t.ndim
    if k == 2:
        px = t.sum(1, keepdims=True)
        py = t.sum(0, keepdims=True)
        mask = t > 0
        return float(np.sum(t[mask] * np.log(t[mask] / (px @ py)[mask])))
    cond_axes = tuple(range(2, k))
    tz = np.moveaxis(t, cond_axes, range(k - 2)).reshape(-1, 2, 2)
    val = 0.0
    for pxy in tz:
        w = pxy.sum()
        if w <= 0:
            continue
        pxy = pxy / w
        px = pxy.sum(1, keepdims=True)
        py = pxy.sum(0, keepdims=True)
        mask = pxy > 0
        val += w * float(np.sum(pxy[mask] * np.log(pxy[mask] / (px @ py)[mask])))
    return val


def youden(channel):
    """Per-endpoint attenuation factor J = sens + spec - 1 (= 2a-1 for symmetric)."""
    sens, spec = channel
    return sens + spec - 1.0


def ci_test(cols, channels=None, correct=False):
    """Conditional-independence test for I(col0 ; col1 | col2..).

    Parameters
    ----------
    cols : list of binary arrays; first two are the tested pair, rest is Z.
    channels : per-column (sensitivity, specificity) tuples (a symmetric flip e is
               (1-e, 1-e)). Required if correct=True.
    correct : if True, reconstruct the latent tensor before computing the statistic
              and test it on the effective sample size n_eff = n * J0^2 * J1^2.

    Returns dict with cmi (nats), statistic, dof, p_value, n, n_eff.
    """
    n = len(cols[0])
    T = joint_tensor(cols)
    kcond = T.ndim - 2
    dof = (2 ** kcond)
    if not correct:
        cmi = _cmi_nats(T)
        stat = 2.0 * n * cmi
        return dict(cmi=cmi, statistic=stat, dof=dof,
                    p_value=float(1 - chi2.cdf(stat, dof)), n=n, n_eff=n)
    mats = [confusion(sens, spec) for (sens, spec) in channels]
    T = reconstruct_latent(T, mats)
    cmi = _cmi_nats(T)
    # Every inverted mode inflates the reconstructed-cell variance; the effective
    # sample size discounts n by the product of Youden factors over ALL corrected
    # modes (tested pair AND conditioning set), not just the pair. For a marginal
    # test this is n*J0^2*J1^2; adding a noisy conditioner M multiplies by J_M^2.
    factor = 1.0
    for ch in channels:
        factor *= youden(ch) ** 2
    n_eff = max(n * factor, 1.0)
    stat = 2.0 * n_eff * cmi
    return dict(cmi=cmi, statistic=stat, dof=dof,
                p_value=float(1 - chi2.cdf(stat, dof)), n=n, n_eff=n_eff)
