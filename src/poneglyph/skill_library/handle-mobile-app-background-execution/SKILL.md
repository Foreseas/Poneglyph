---
name: handle-mobile-app-background-execution
description: "Use this when mobile apps need to do work in the background (uploads, sync, location, timers) on iOS and Android. Covers OS limits (iOS background tasks, BGTaskScheduler, Android WorkManager, Doze, foreground services types in Android 14), process death, and resuming state."
metadata:
  version: "1.0.1"
  tags: "mobile-background, workmanager, bgtaskscheduler, doze, foreground-service, ios, android"
  example-task: "Photo uploads in our app stop when the user switches apps, and nightly sync never runs on some Android phones. Fix background execution."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle mobile app background execution

## Decision table

| Situation | Do |
| --- | --- |
| Deferrable guaranteed work on Android | WorkManager with constraints (network, charging) |
| User-visible long work on Android | foreground service with declared type (Android 14 requires foregroundServiceType); dataSync runs at most 6 h per 24 h (Android 15), handle onTimeout |
| Large uploads on iOS | background URLSession (continues when app is suspended) |
| Periodic refresh on iOS | BGAppRefreshTask/BGProcessingTask; timing decided by the OS |

## Commands and code

```kotlin
val req = OneTimeWorkRequestBuilder<UploadWorker>()
    .setConstraints(Constraints(requiredNetworkType = NetworkType.CONNECTED))
    .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
    .build()
WorkManager.getInstance(ctx).enqueueUniqueWork("upload-$id", ExistingWorkPolicy.KEEP, req)
// iOS: URLSessionConfiguration.background(withIdentifier: "uploads")
```

## Pitfalls

- Exact periodic timing is not available on either platform; design for opportunistic execution.
- Android OEM battery optimizations kill background work more aggressively than stock Android; test on such devices.
- The process can be killed anytime; persist progress and make work resumable.
- iOS background fetch time is limited (~30 seconds); call the completion handler or the app gets throttled.
