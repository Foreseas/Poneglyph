---
name: run-apps-as-windows-services
description: "Use this when running a .NET or other app as a Windows Service or scheduled task. Covers UseWindowsService in .NET hosts, sc.exe create/config, service accounts (LocalService, virtual accounts, gMSA), working directory being System32, recovery options, event log, and Task Scheduler alternatives."
metadata:
  version: "1.0.1"
  tags: "windows-service, sc-exe, usewindowsservice, task-scheduler, service-accounts, dotnet, windows"
  example-task: "Turn our .NET 8 worker into a Windows Service that restarts on failure, runs with least privilege, and logs to the Event Log."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Run apps as windows services

## Decision table

| Situation | Do |
| --- | --- |
| .NET worker | Microsoft.Extensions.Hosting.WindowsServices + builder.Services.AddWindowsService() |
| Install | sc.exe create with binPath and start= auto (space after = is required) |
| Account | virtual account NT SERVICE\<name> or gMSA for network access; not LocalSystem |
| Recovery | sc.exe failure with restart actions and reset period |

## Commands and code

```powershell
sc.exe create AcmeWorker binPath= "C:\Apps\Acme\Acme.Worker.exe" start= delayed-auto obj= "NT SERVICE\AcmeWorker"
sc.exe failure AcmeWorker reset= 86400 actions= restart/5000/restart/5000/restart/60000
# recovery runs only on a non-zero exit: set Environment.ExitCode on fatal errors (StopHost exits cleanly)
sc.exe description AcmeWorker "Acme background worker"
Start-Service AcmeWorker; Get-Service AcmeWorker
# app: builder.Services.AddWindowsService(o => o.ServiceName = "AcmeWorker");
```

## Pitfalls

- The working directory of a service is C:\Windows\System32; resolve files relative to AppContext.BaseDirectory.
- Services have no desktop or user profile drives; mapped network drives are not available, use UNC paths.
- Startup must report running within the service control timeout (30s default), or report SERVICE_START_PENDING with wait hints during long initialization.
- Grant the virtual account rights to its folders explicitly (icacls).
