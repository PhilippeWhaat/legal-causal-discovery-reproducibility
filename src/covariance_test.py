"""Covariance-aware conditional-independence test under binary misclassification.

The observed cell-probability vector q and latent vector p obey q = A p, where
A is the Kronecker product of the per-variable confusion matrices.  The inverse
matrix estimate is p_hat = A^{-1} q_hat.  Unlike a scalar ``effective sample
size'', the covariance below retains the prevalence- and channel-dependent
multinomial geometry:

    Var(p_hat) = A^{-1} Var(q_hat) A^{-T}.

For every configuration z of the conditioning variables, conditional
independence of binary X and Y is the determinant constraint

    h_z(p) = p_00z p_11z - p_01z p_10z = 0.

The delta method propagates Var(p_hat) through these constraints and yields a
Wald statistic.  No negative cell is clipped: a negative reconstructed cell is
reported as a finite-sample diagnostic because clipping changes the estimator
and invalidates its reference distribution.  By default no numerical tolerance
is applied; ``negative_tolerance`` allows cells down to minus that value, for
example to absorb floating-point rounding of a cell that is exactly zero.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import chi2

import measurement_error as mec


def _operator(channels):
    out = np.array([[1.0]])
    for channel in channels:
        out = np.kron(out, mec.confusion(*channel))
    return out


def _constraints(p, n_variables):
    """Return determinant constraints and their Jacobian."""
    n_z = 2 ** (n_variables - 2)
    stride = n_z
    values = np.empty(n_z)
    jac = np.zeros((n_z, len(p)))
    for z in range(n_z):
        ids = np.array([z, stride + z, 2 * stride + z, 3 * stride + z])
        p00, p01, p10, p11 = p[ids]
        values[z] = p00 * p11 - p01 * p10
        jac[z, ids] = (p11, -p10, -p01, p00)
    return values, jac


def _shared_channel_jacobian(q, channels, epsilon=1e-6):
    """Derivative of p_hat with respect to one shared sensitivity/specificity."""
    deriv = np.zeros((len(q), 2))
    for j in range(2):
        plus = [list(c) for c in channels]
        minus = [list(c) for c in channels]
        for c in plus:
            c[j] += epsilon
        for c in minus:
            c[j] -= epsilon
        pp = np.linalg.solve(_operator([tuple(c) for c in plus]), q)
        pm = np.linalg.solve(_operator([tuple(c) for c in minus]), q)
        deriv[:, j] = (pp - pm) / (2 * epsilon)
    return deriv


def ci_test(cols, channels, shared_channel_cov=None, groups=None,
            rank_tolerance=1e-10, negative_tolerance=0.0):
    """Test X independent of Y given remaining binary columns.

    ``channels`` contains (sensitivity, specificity) for every column.  When a
    single pooled channel is applied to all variables, ``shared_channel_cov``
    may provide its 2-by-2 estimation covariance.  The returned statistic then
    includes validation-sample uncertainty as well as main-sample uncertainty.
    """
    n = len(cols[0])
    q = mec.joint_tensor(cols).ravel()
    A = _operator(channels)
    if abs(np.linalg.det(A)) < 1e-14:
        raise ValueError("measurement channel is numerically singular")
    B = np.linalg.inv(A)
    p = B @ q
    feasible = bool(p.min() >= -negative_tolerance)

    if groups is None:
        cov_q = (np.diag(q) - np.outer(q, q)) / n
    else:
        groups = np.asarray(groups)
        if len(groups) != n:
            raise ValueError("groups must have one entry per row")
        k = len(cols)
        cell = np.zeros(n, dtype=int)
        for col in cols:
            cell = 2 * cell + np.asarray(col, dtype=int)
        one_hot = np.eye(2 ** k)[cell]
        scores = []
        for group in np.unique(groups):
            rows = groups == group
            scores.append((one_hot[rows] - q).sum(axis=0))
        scores = np.asarray(scores)
        g = len(scores)
        correction = g / (g - 1) if g > 1 else 1.0
        cov_q = correction * (scores.T @ scores) / (n ** 2)
    cov_p = B @ cov_q @ B.T
    if shared_channel_cov is not None:
        dtheta = _shared_channel_jacobian(q, channels)
        cov_p = cov_p + dtheta @ np.asarray(shared_channel_cov) @ dtheta.T

    h, jac = _constraints(p, len(cols))
    cov_h = jac @ cov_p @ jac.T
    scale = max(float(np.linalg.norm(cov_h, ord=2)), 1.0)
    rank = int(np.linalg.matrix_rank(cov_h, tol=rank_tolerance * scale))
    if rank == 0:
        return dict(p_value=1.0, statistic=0.0, dof=0, n=n,
                    min_latent_cell=float(p.min()), feasible=feasible)
    statistic = float(h @ np.linalg.pinv(cov_h, rcond=rank_tolerance) @ h)
    p_value = float(chi2.sf(max(statistic, 0.0), rank))
    return dict(p_value=p_value, statistic=statistic, dof=rank, n=n,
                min_latent_cell=float(p.min()), feasible=feasible,
                latent_probabilities=p)
