---
name: store-and-verify-passwords
description: "Store and verify user passwords with a slow, salted password hash such as Argon2id."
metadata:
  version: "1.0.0"
  tags: "password-hashing, passwords, argon2, bcrypt"
  example-task: "Our users table keeps SHA-256 password hashes; migrate to Argon2id."
---

# Store and verify passwords

Hash with Argon2id, verify in constant time and rehash on login.
