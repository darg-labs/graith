"""Unit tests for the npz-mlp policy loader (graith.policies)."""

from types import SimpleNamespace

import numpy as np
import pytest

from graith.policies import NpzMlpPolicy, PolicyError, load_policy


def _write_npz(tmp_path, layers):
    """Write a hand-made npz-mlp payload from [(weights, bias), ...]."""
    arrays = {"n_layers": np.array(len(layers))}
    for i, (weights, bias) in enumerate(layers):
        arrays[f"w{i}"] = np.array(weights, dtype=float)
        arrays[f"b{i}"] = np.array(bias, dtype=float)
    path = tmp_path / "policy.npz"
    np.savez(path, **arrays)
    return path


# Non-square (2 out x 3 in): logits are [obs0, obs2], so a transposed
# weight matrix would not even multiply, let alone pick action 1.
ONE_LAYER = [([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]], [0.0, 0.0])]

# Hidden pre-activations are [1, -2] for obs [1]. Action 0 sums the
# hidden units, action 1 is a constant 0.5: tanh sums to about -0.20
# (action 1 wins), relu sums to 1.0 (action 0 wins).
TWO_LAYERS = [
    ([[1.0], [-2.0]], [0.0, 0.0]),
    ([[1.0, 1.0], [0.0, 0.0]], [0.0, 0.5]),
]


def test_one_layer_forward_pass_and_act(tmp_path):
    policy = NpzMlpPolicy(_write_npz(tmp_path, ONE_LAYER))
    assert policy.logits(np.array([1.0, 10.0, 2.0])) == pytest.approx([1.0, 2.0])
    assert policy.act(None, [1.0, 10.0, 2.0], {}) == 1
    assert policy.act(None, [3.0, 10.0, 2.0], {}) == 0
    assert policy.delegates is False
    assert policy.reset(None, 0) is None


@pytest.mark.parametrize(
    ("activation", "expected_action"), [("tanh", 1), ("relu", 0)]
)
def test_two_layer_activation_changes_action(tmp_path, activation, expected_action):
    policy = NpzMlpPolicy(_write_npz(tmp_path, TWO_LAYERS), activation=activation)
    assert policy.act(None, [1.0], {}) == expected_action


def test_action_mask_forces_a_different_action(tmp_path):
    policy = NpzMlpPolicy(_write_npz(tmp_path, ONE_LAYER), mask="info.action_mask")
    obs = [1.0, 10.0, 2.0]  # unmasked argmax is action 1
    assert policy.act(None, obs, {"action_mask": [True, False]}) == 0
    assert policy.act(None, obs, {"action_mask": [True, True]}) == 1
    # A declared mask missing from info is an error, not a silent argmax.
    with pytest.raises(KeyError, match="action_mask"):
        policy.act(None, obs, {})


def test_object_array_is_refused_without_pickle(tmp_path):
    path = tmp_path / "evil.npz"
    np.savez(
        path,
        n_layers=np.array(1),
        w0=np.array([{"payload": True}], dtype=object),
        b0=np.array([0.0]),
    )
    with pytest.raises(ValueError, match="Object arrays cannot be loaded"):
        NpzMlpPolicy(path)


def _bundle(policy):
    return SimpleNamespace(manifest={"policy": policy})


def test_load_policy_refuses_sb3_zip():
    bundle = _bundle({"kind": "sb3-ppo", "format": "sb3-zip", "weights": "p.zip"})
    with pytest.raises(PolicyError, match="npz-mlp"):
        load_policy(bundle)


def test_load_policy_refuses_lerobot():
    with pytest.raises(PolicyError, match="lerobot"):
        load_policy(_bundle({"kind": "lerobot"}))


def test_load_policy_loads_npz_mlp(tmp_path):
    weights = _write_npz(tmp_path, ONE_LAYER)
    bundle = SimpleNamespace(
        manifest={
            "policy": {
                "kind": "sb3-ppo",
                "format": "npz-mlp",
                "weights": "policy.npz",
                "mask": "info.action_mask",
            }
        },
        path=lambda _rel: weights,
    )
    policy = load_policy(bundle)
    assert isinstance(policy, NpzMlpPolicy)
    assert policy.act(None, [1.0, 10.0, 2.0], {"action_mask": [True, False]}) == 0
