# Validation status

- Nine Python regressions passed on Linux: missing/invalid secrets, legacy VNC password length/ASCII checks, bounded session duration, refusal to run native setup on this Linux host, TCC schema rejection and limited/idempotent TCC grants in a temporary SQLite database.
- `bash -n` passed for all shell helpers.
- Python compilation passed for all Python helpers.
- The desktop workflow YAML was parsed and checked locally: workflow_dispatch only, contents: read, 300-minute job limit, pinned action commits and no cancellation of a previous session.
- GitHub Actions validation also passed: https://github.com/juffe84/testmac/actions/runs/51801355244.
- The pinned Tailscale action source was checked for userspace daemon arguments; the workflow restores the original DNS servers after its automatic macOS MagicDNS configuration.
- No real GitHub secret was used in these local tests.
- The user has now run a real macOS job, connected over private VNC and shown a working macOS desktop with a running `testmac` session. Input also reached Terminal (`whoami` returned `testmac`). This confirms the tested runner/session, not every future image or client.

The TCC setup intentionally uses internal macOS database fields. Apple and GitHub image changes may require maintenance. A successful RFB greeting proves the VNC listener, not a fully functioning GUI/control session.

## First macOS run feedback

The first reported native setup run reached PF setup, then failed at resetting
the existing runner password with `eDSAuthFailed`. Setup now creates a separate
`testmac` account and verifies its password with `dscl -authonly` before
enabling screen sharing. The user confirmed this account works on macOS.
The `pfctl -f` and ALTQ messages in the reported log were not the terminating
error; the failed password reset exited with code 10.

## Interactive application approvals

The working standard account could not authenticate the administrator prompt
for opening the user's unsigned test application. New sessions now create
`testmac` with `sysadminctl -admin` and check its admin group membership before
publishing connection information. This revision needs a fresh macOS session
to verify the application approval dialog; existing running VMs are unchanged.
