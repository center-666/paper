"""Report the completed healthy stratum directly from 150 validated blocks."""
import json
from pathlib import Path
from register_formal import digest,verify
from summarize_formal import binomial,read_group

HERE=Path(__file__).resolve().parent


def main():
    verify()
    rows,_,hashes=read_group("normal",0,0.,3000,digest(HERE/"registration.json"))
    active=sum(r["reasons"].get("verified",0)>0 for r in rows)
    zero=all(r["metrics"]["SIBC"]["active_steps"]==0 for r in rows)
    moved=sum(r["metrics"]["PC-window"]["active_steps"]>0 for r in rows)
    result={"completed_stratum":"normal","episodes":len(rows),"steps_per_episode":608,
            "registered_blocks":len(hashes),"sibc_any_issued_nonzero_action_608":active,
            "sibc_healthy_action_probability_95_exact":binomial(active,len(rows)),
            "sibc_all_window_actions_zero":zero,"pc_window_nonzero_episodes_within_512":moved,
            "formal_window": [50,561],"communications":sum(r["communications"] for r in rows),
            "total_clock_steps":608*len(rows),"queries":4*len(rows),
            "coverage_query_exclusions":sum(r["coverage_failures"] for r in rows),
            "undecidable_true_parameter_membership":sum(r["coverage_unresolved"] for r in rows),
            "interval_omission_steps":sum(r["interval_failure_steps"] for r in rows),
            "action_definition":"FixedDirectionSIBC.step emits a nonzero displacement only with reason verified"}
    (HERE/"results/healthy_stratum_audit.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result))


if __name__=="__main__":
    main()
