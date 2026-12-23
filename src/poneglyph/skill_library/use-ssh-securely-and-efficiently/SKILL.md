---
name: use-ssh-securely-and-efficiently
description: "Use this when connecting to servers via SSH, jump hosts, port forwards or automation. Covers ~/.ssh/config with ProxyJump, ControlMaster multiplexing, ed25519 keys and agent forwarding risks, host key verification (no StrictHostKeyChecking=no), SSH certificates, and hardening sshd."
metadata:
  version: "1.0.1"
  tags: "ssh, proxyjump, ssh-config, controlmaster, host-keys, agent-forwarding, ssh-hardening"
  example-task: "We reach private servers via a bastion with agent forwarding and disabled host key checks in scripts. Make it secure and faster."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use ssh securely and efficiently

## Decision table

| Situation | Do |
| --- | --- |
| Reach private hosts | ProxyJump bastion (no agent forwarding needed) |
| Many sequential connections (Ansible, scripts) | ControlMaster auto + ControlPersist |
| Automation host keys | pre-populate known_hosts (ssh-keyscan output checked against a known fingerprint, since keyscan itself is open to MITM, or SSH CA host certificates) |
| Server | PasswordAuthentication no, PermitRootLogin no or prohibit-password, key or certificate auth only |

## Commands and code

```ssh-config
Host bastion
  HostName bastion.example.com
  User ops
Host 10.0.*
  ProxyJump bastion
  User deploy
Host *
  IdentitiesOnly yes
  ControlMaster auto
  ControlPath ~/.ssh/cm-%C
  ControlPersist 10m
# ssh-keygen -t ed25519 -C ops@laptop
```

## Pitfalls

- ForwardAgent lets root on the remote host use your agent to log in elsewhere as you; avoid, use ProxyJump.
- StrictHostKeyChecking=no plus UserKnownHostsFile=/dev/null disables MITM protection entirely.
- Too many keys in the agent cause 'Too many authentication failures'; IdentitiesOnly with IdentityFile per host.
- Port forwards bound to 0.0.0.0 (GatewayPorts) expose services to the network.
