---
name: protect-tokens-on-mobile-devices
description: "Use this when a mobile app stores tokens, keys or sensitive data on the device. Covers iOS Keychain accessibility classes, Android Keystore and EncryptedSharedPreferences status, biometric-bound keys, not hardcoding API secrets in the binary, backups, and jailbreak/root considerations."
metadata:
  version: "1.0.1"
  tags: "mobile-security, keychain, android-keystore, token-storage, biometrics, secrets, ios"
  example-task: "Our React Native app stores the refresh token in AsyncStorage and a third-party API secret in the JS bundle. Fix storage."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Protect tokens on mobile devices

## Decision table

| Situation | Do |
| --- | --- |
| Auth tokens | Keychain (iOS) / Keystore-backed encryption (Android) via react-native-keychain or expo-secure-store |
| Require user presence | keys with biometric access control (SecAccessControl, setUserAuthenticationRequired) |
| Third-party API secrets | keep on your backend; app calls your backend; binaries are extractable |
| Exclude from backups | kSecAttrAccessible...ThisDeviceOnly, android:allowBackup rules (allowBackup=false does not stop device-to-device transfer on some devices) |

## Commands and code

```swift
let q: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
  kSecAttrAccount as String: "refresh",
  kSecValueData as String: token,
  kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly]
SecItemAdd(q as CFDictionary, nil)  // on rotation: errSecDuplicateItem, so call SecItemUpdate
// Android: Jetpack Security EncryptedSharedPreferences is deprecated; use Keystore + Tink or DataStore with your own Keystore key
```

## Pitfalls

- AsyncStorage, SharedPreferences and UserDefaults are plain files; never for tokens.
- Anything in the app bundle (keys, endpoints) can be extracted with standard tools; obfuscation only slows attackers.
- Keychain items survive app uninstall on iOS; clear them on first launch if needed.
- Root/jailbreak detection is bypassable; use it for risk signals, not as the only control.
