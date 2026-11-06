"""Small deterministic checks for membership-summary arithmetic."""
import csv
from scripts.summarize_qpu_membership import edge_summary, rq2_membership_association


def write(path, records):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def test_edge_means_are_weighted_by_paired_records(tmp_path):
    path = tmp_path / "edges.csv"
    common = dict(split="test", merger="consensus_frozen", budget=40000,
                  epsilon=0.005, source_size=2, added_qpu="Q", method="H")
    write(path, [
        dict(common, n=2, mean_ideal_tvd_change_on_add=-0.10,
             mean_executed_shots_change_on_add=100,
             fraction_adding_qpu_improves_ideal_tvd=1),
        dict(common, n=6, mean_ideal_tvd_change_on_add=0.02,
             mean_executed_shots_change_on_add=300,
             fraction_adding_qpu_improves_ideal_tvd=0.5),
    ])
    result = edge_summary(path, methods=("H",))
    assert len(result) == 2
    assert abs(result[0]["mean_added_minus_original_ideal_tvd"] + 0.01) < 1e-12
    assert abs(result[0]["fraction_add_improves_ideal_tvd"] - .625) < 1e-12


def test_membership_association_is_not_a_qpu_causal_effect(tmp_path):
    path = tmp_path / "rq2.csv"
    common = dict(budget=40000, merger="consensus_frozen",
                  lhs_policy="DSS_HA", rhs_policy="VAR_HA")
    write(path, [
        dict(common, subset="A+B", n=10, mean_delta_tvd=0.01),
        dict(common, subset="B+C", n=30, mean_delta_tvd=-0.03),
    ])
    output = rq2_membership_association(path)
    entry = next(x for x in output if x["qpu"] == "B"
                 and x["membership"] == "present")
    assert abs(entry["mean_lhs_minus_rhs_ideal_tvd"] + 0.02) < 1e-12
    absent = next(x for x in output if x["qpu"] == "A"
                  and x["membership"] == "absent")
    assert absent["subset_observation_weighted_n"] == 30
