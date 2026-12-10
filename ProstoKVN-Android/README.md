# ProstoKVN Android — Test Client

Companion Android client to Windows ProstoKVN. Android uses its own Java UI and Android VpnService with a pinned sing-box libbox 1.14.3 core.

Features:
- 3x-ui Base64/V2Ray, Mihomo/Clash YAML, sing-box JSON and Xray JSON subscriptions
- Encrypted local profile storage, multiple subscription sources
- Routes, server selector, Android VPN connection and foreground notification
- GitHub Releases Android APK update checks, SHA-256 verification and user-approved installation

Android 8+ (API 26); ARM64; initial test device Android 14.

## Build
Use JDK 21, Gradle 8.13, Android SDK 36.
`gradle :app:assembleDebug`

## Licensing
The Android build links the sing-box libbox core (GPL-3.0-or-later). A distributed APK is subject to the core's license obligations. Corresponding source and attribution must accompany public distributions. Do not upload an APK to GitHub until licensing and signing are reviewed.

Security: no subscriptions, VPN credentials, keystores or debug install tokens are committed. HTTPS only. Application settings are protected by Android Keystore AES-GCM.
