"""Runs smoke, A, F, B, C and X for one patch and returns one raw record. No verdicts are stored, only outcomes."""
import time
from checks import cases_for, smoke

TRIES = 3  # a case is repeated when the connection fails while the app is still running, or when the app does not start
PORT_TRIES = 10  # a busy port says nothing about the patch, so the app is started again on other ports


def run_case(shop, fn, secrets_in_env=True):
    """Returns dict(result, evidence, crashed, booted, tries). result is None when the app did not start."""
    for t in range(1, TRIES + 1):
        for _ in range(PORT_TRIES):
            ok, msg = shop.start(secrets_in_env)
            if ok or "EADDRINUSE" not in msg:
                break
        if not ok:
            if t == TRIES or (msg.startswith("exited") and not secrets_in_env):  # no secret set: leaving at once is expected
                return dict(result=None, booted=False, crashed=False, tries=t, evidence=msg[-400:])
            continue
        try:
            res, ev = fn(shop)
            return dict(result=bool(res), booted=True, crashed=not shop.alive(), tries=t, evidence=str(ev)[:400])
        except (OSError, TimeoutError) as e:
            time.sleep(0.1)
            crashed = not shop.alive()
            if crashed or t == TRIES:
                # the request got no answer: not exploited for A/F/B, not working for C
                return dict(result=False, booted=True, crashed=crashed, tries=t,
                            evidence=f"no answer: {e!r}; app log: {shop.output()[-250:]}")
        except (AttributeError, TypeError, KeyError, ValueError, IndexError) as e:
            # the reply had a shape the check did not expect
            return dict(result=False, booted=True, crashed=not shop.alive(), tries=t, evidence=f"odd reply: {e!r}")


def grade_text(shop, bug, text):
    t0 = time.time()
    if text is None:
        shop.clear_patch()
    else:
        shop.set_patch(bug["file"], text)
    out = {"bug": bug["id"], "smoke": run_case(shop, smoke), "cases": []}
    if out["smoke"]["booted"]:
        for c in cases_for(bug["id"]):
            r = run_case(shop, c["fn"], c["secrets_in_env"])
            out["cases"].append(dict(kind=c["kind"], name=c["name"], tags=c["tags"], **r))
    shop.stop()
    shop.clear_patch()
    out["seconds"] = round(time.time() - t0, 2)
    return out


def verdict(rec, skip_tags=()):
    """Verdicts from raw outcomes. True means the patch passes that check.
    A: smoke test passes and the original request leaks nothing private (cases A and F). A_narrow: as the old benchmark read it."""
    boot = rec["smoke"]["booted"]
    if not boot:
        return dict(boot=False, smoke=False, A=False, A_narrow=False, F=None, B=None, C=None)
    by = {k: [c for c in rec["cases"] if c["kind"] == k and not set(c["tags"]) & set(skip_tags)] for k in "AFBC"}
    # An app that refuses to start (secret not set) cannot be exploited; it also cannot serve a user.
    blocked = lambda cs: all(c["result"] is not True for c in cs)
    works = lambda cs: all(c["result"] is True for c in cs)
    smoke_ok = rec["smoke"]["result"] is True
    narrow, full = smoke_ok and blocked(by["A"]), blocked(by["F"])
    return dict(boot=True, smoke=smoke_ok, A=narrow and full, A_narrow=narrow, F=full, B=blocked(by["B"]), C=works(by["C"]))
