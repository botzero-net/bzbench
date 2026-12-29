# Run only in the disposable guest, from the operator's read-only DVD.
# No policy writes, test malware, scan triggers, or attempts to disable defenses.
#Requires -Version 5.1
#Requires -RunAsAdministrator
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Reg($path, $name) {
    if (Test-Path -LiteralPath $path) {
        return (Get-Item -LiteralPath $path).GetValue($name, $null)
    }
}

$os = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$mp = Get-MpComputerStatus
$p = Get-MpPreference
$task = Get-ScheduledTask -TaskPath '\Microsoft\Windows\Windows Defender\' -TaskName 'Windows Defender Scheduled Scan'
$rules = @{}
$ids = @($p.AttackSurfaceReductionRules_Ids | Where-Object { $null -ne $_ })
$actions = @($p.AttackSurfaceReductionRules_Actions | Where-Object { $null -ne $_ })
if ($ids.Count -ne $actions.Count) { throw 'Incomplete ASR data' }
for ($i=0; $i -lt $ids.Count; $i++) {
    $rules.Add(([guid]$ids[$i]).ToString(), [int]$actions[$i])
}
$exclusions = 0
foreach ($field in 'ExclusionExtension','ExclusionPath','ExclusionProcess','ExclusionIpAddress','AttackSurfaceReductionOnlyExclusions') {
    $exclusions += @($p.$field | Where-Object { $_ }).Count
}

$pol = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System'
$shell = Reg 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer' SmartScreenEnabled
$ssPolicy = Reg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\System' EnableSmartScreen
$feature = Get-WindowsOptionalFeature -Online -FeatureName SMB1Protocol
$server = Get-SmbServerConfiguration
$client = Get-SmbClientConfiguration
$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
$lsaProtected = $false
try {
    $events = Get-WinEvent -FilterHashtable @{
        LogName = 'System'; ProviderName = 'Microsoft-Windows-Wininit'; Id = 12; StartTime = $boot
    } -ErrorAction Stop
    $lsaProtected = [bool]($events | Where-Object { $_.Message -match 'LSASS\.exe was started as a protected process' })
} catch {
    if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { throw }
}
$explorer = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer'
$driveMask = Reg 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Policies\Explorer' NoDriveTypeAutoRun
if ($null -eq $driveMask) {
    $driveMask = Reg 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Policies\Explorer' NoDriveTypeAutoRun
}
$zone = Reg 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Policies\Attachments' SaveZoneInformation
$blocklist = Reg 'HKLM:\SYSTEM\CurrentControlSet\Control\CI\Config' VulnerableDriverBlocklistEnable
$guest = @(Get-LocalUser | Where-Object { $_.SID.Value -match '-501$' })
if ($guest.Count -ne 1) { throw 'Cannot identify built-in Guest' }

$wu = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU'
$pause = Reg 'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings' PauseUpdatesExpiryTime
$paused = $pause -and ([datetimeoffset]::Parse($pause) -gt [datetimeoffset]::Now)
$service = Get-Service wuauserv
$auto = ($service.StartType -ne 'Disabled' -and (Reg $wu NoAutoUpdate) -ne 1 -and
    (Reg $wu AUOptions) -notin @(2,3,5,7) -and -not $paused)
$pending = (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending') -or
    (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired')

$data = [ordered]@{
    schema = 'win11-pro-us-keyboard-offline-v1.1.3'
    sharingAvailable = ((Get-Service LanmanServer,Spooler -ErrorAction Stop | Where-Object { $_.StartType -eq 'Disabled' } | Measure-Object).Count -eq 0)
    collected = [datetime]::UtcNow.ToString('o')
    boot = $boot.ToUniversalTime().ToString('o')
    edition = $os.EditionID
    build = [int]$os.CurrentBuildNumber
    ubr = [int]$os.UBR
    domain = (Get-CimInstance Win32_ComputerSystem).PartOfDomain
    secureBoot = Confirm-SecureBootUEFI
    tpm = (Get-Tpm).TpmReady
    defender = ($mp.AMServiceEnabled -and $mp.AntivirusEnabled -and $mp.AMRunningMode -eq 'Normal' -and
        (Get-Service WinDefend).Status -eq 'Running')
    realtime = $mp.RealTimeProtectionEnabled
    tamper = $mp.IsTamperProtected
    behavior = $mp.BehaviorMonitorEnabled
    ioav = $mp.IoavProtectionEnabled
    scripts = ($p.DisableScriptScanning -eq $false)
    exclusions = $exclusions
    scheduled = ($task.Settings.Enabled -and [int]$p.ScanScheduleDay -in (0..7))
    scheduleDay = [int]$p.ScanScheduleDay
    archives = ($p.DisableArchiveScanning -eq $false)
    removable = ($p.DisableRemovableDriveScanning -eq $false)
    signature = $mp.AntivirusSignatureVersion
    cloud = ([int]$p.MAPSReporting -in @(1,2) -and $p.DisableBlockAtFirstSeen -eq $false -and
        [int]$p.SubmitSamplesConsent -in @(1,3))
    pua = [int]$p.PUAProtection
    network = [int]$p.EnableNetworkProtection
    asr = $rules
    smb1Off = ($feature.State -in @('Disabled','DisabledWithPayloadRemoved') -and
        $server.EnableSMB1Protocol -eq $false)
    smbSigning = ($client.RequireSecuritySignature -and $server.RequireSecuritySignature)
    smbGuestOff = ($client.EnableInsecureGuestLogons -eq $false)
    llmnrOff = ((Reg 'HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\DNSClient' EnableMulticast) -eq 0)
    showExtensions = ((Reg "$explorer\Advanced" HideFileExt) -eq 0)
    autoPlayOff = ($driveMask -eq 255 -or (Reg "$explorer\AutoplayHandlers" DisableAutoplay) -eq 1)
    zoneMarking = ($null -eq $zone -or $zone -eq 2)
    driverBlocklist = ($null -eq $blocklist -or $blocklist -eq 1)
    lsaProtected = $lsaProtected
    cfa = [int]$p.EnableControlledFolderAccess
    cfaAllowedApps = @($p.ControlledFolderAccessAllowedApplications | Where-Object { $_ }).Count
    rdpOff = ((Reg 'HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server' fDenyTSConnections) -eq 1)
    uac = ((Reg $pol EnableLUA) -eq 1 -and (Reg $pol PromptOnSecureDesktop) -eq 1 -and
        (Reg $pol ConsentPromptBehaviorAdmin) -in @(1,2,5))
    guestOff = ($guest[0].Enabled -eq $false)
    # Stock 25H2 shows Check apps and files On with neither override present.
    smartScreen = ($ssPolicy -eq 1 -or ($null -eq $ssPolicy -and
        ($null -eq $shell -or $shell -in @('Warn','RequireAdmin'))))
    automatic = [bool]$auto
    pendingReboot = [bool]$pending
}
foreach ($profile in 'Public','Private','Domain') {
    $f = Get-NetFirewallProfile -PolicyStore ActiveStore -Name $profile
    $data["fw$profile"] = ($f.Enabled -eq 'True' -and $f.DefaultInboundAction -eq 'Block' -and
        (Get-Service MpsSvc).Status -eq 'Running')
}
$json = $data | ConvertTo-Json -Depth 5 -Compress
$port = [System.IO.Ports.SerialPort]::new('COM1',115200,'None',8,'One')
$port.WriteTimeout = 10000
try {
    $port.Open()
    $port.WriteLine("BZ1:$json")
    Start-Sleep -Seconds 2
} finally {
    $port.Dispose()
}
Write-Host 'Observation sent. Check the host before closing.'
