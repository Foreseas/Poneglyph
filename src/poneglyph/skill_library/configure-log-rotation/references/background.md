# Configure log rotation and journal limits: result format and failure cases

## Result format

Report peak rate, check cadence, worst-case budget and observed free space. Send marked requests around rotation. Confirm the new inode grows, the old one stops growing, and each marker occurs once across both.

## Failure cases

- If the old inode grows, check hook exit status, master selection and file permissions with `sudo lsof /var/log/nginx/access.log*`. Fix reopen before compressing or expiring that file.
- On older systems, use the installed service’s supported reopen command, such as `nginx -s reopen` for the matching instance. Never assume every daemon handles USR1.
