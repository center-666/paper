"""Check interval initialization, empty intersection and per-step recovery."""
import json

from closure_runtime import ClosureOnline, HERE, setup
import numpy as np


def main():
    exp = setup()
    box = exp.frozen.Interval()
    H = np.array([[1.,0.],[.5,0.]])
    d = np.array([1.,0.])
    assert box.update(H,d,0) and box.box is None and box.d is None
    assert box.update(H,d,100)
    assert np.all(box.box[1]>0) and (box.action(H)[0] != 0).any()
    old = (*[value.copy() for value in box.box], box.d.copy())
    assert not box.update(H,-d,100)
    for a,b in zip(old,(*box.box,box.d),strict=True):
        np.testing.assert_array_equal(a,b)

    risk = .01
    name = f"SIBC-{risk}"
    model = ClosureOnline({name:("SIBC",risk)}, {})
    saved_decision = exp.pa.decision
    calls = iter([d,-d])
    try:
        exp.pa.decision = lambda receiver,search,verify,risks: (next(calls),{risk:(100,True)})
        synthetic = [(0,True,0.,.71), (1,True,.1,.71), (2,False,.1,None)]
        outcomes = []
        for frame in synthetic:
            _,_,_,action = model.step(frame)
            outcomes.append((model.allow[name],bool(action[0].any())))
        assert outcomes == [(True,True),(False,False),(True,True)], outcomes
    finally:
        exp.pa.decision = saved_decision
    output = {"synthetic_interval_paths": ["initial zero", "positive initialization", "empty intersection",
                                          "preserve old interval/direction", "zero action at failure",
                                          "following silent step resumes"], "allowed_and_active": outcomes}
    (HERE/"BOUNDARY_VERIFICATION.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf8")
    print(output)


if __name__ == "__main__":
    main()
