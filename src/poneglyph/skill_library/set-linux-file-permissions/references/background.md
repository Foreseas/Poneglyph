# Set Linux file permissions for shared service data: result format and failure cases

## Result format

Return a principal-by-operation matrix and effective ACLs. Verify `sudo -u reader cat "$dir/probe"` returns the marker while `sudo -u reader test ! -w "$dir/probe"` and `sudo -u reader test ! -w "$dir"` both succeed. Test an unrelated account for denial.

## Failure cases

- If group membership changed, restart or reauthenticate the consumer and recheck its actual supplementary groups. If mode checks pass, inspect mount flags, security labels and unit sandbox restrictions.
- If only existing files fail, repair those files individually after reviewing their ACLs. Recursive chmod can add execute bits or expose unrelated data.
