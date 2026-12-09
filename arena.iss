#define MyAppVersion "1.0.0"
#define MinVCRuntime GetEnv("ARENA_MIN_VC_RUNTIME")
#if MinVCRuntime == ""
  #error "Build with build_windows.ps1 to determine the Microsoft runtime prerequisite"
#endif
[Setup]
AppId=ArenaChessPairingAssistant
AppName=Arena Pairing
AppVersion={#MyAppVersion}
VersionInfoVersion={#MyAppVersion}.0
AppPublisherURL=https://github.com/gijsbers/arena-pairing
AppSupportURL=https://github.com/gijsbers/arena-pairing/issues
AppUpdatesURL=https://github.com/gijsbers/arena-pairing/releases
DefaultDirName={localappdata}\Programs\Arena Pairing
DefaultGroupName=Arena Pairing
DisableProgramGroupPage=yes
OutputDir=installer
OutputBaseFilename=ArenaPairing-v{#MyAppVersion}-Windows-x64-Setup
SetupIconFile=assets\arena.ico
UninstallDisplayIcon={app}\ArenaPairing.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
UsePreviousAppDir=yes
UninstallLogMode=append
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "dutch"; MessagesFile: "compiler:Languages\Dutch.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
[CustomMessages]
english.VCRuntimeRequired=Arena Pairing requires Microsoft Visual C++ Redistributable (x64).
english.VCRuntimeMinimum=Minimum required version: %1
english.VCRuntimeCurrent=Detected installed version: %1
english.VCRuntimeUnknown=not detected
english.VCRuntimePublisher=Publisher: Microsoft Corporation
english.VCRuntimeFile=Installer: VC_redist.x64.exe
english.VCRuntimeSize=Download size: approximately 18 MB (may vary)
english.VCRuntimeSource=Official download: %1
english.VCRuntimeDocs=Microsoft documentation: %1
english.VCRuntimeTerms=Microsoft licence terms: %1
english.VCRuntimeExplanation=This system-wide runtime supplies libraries needed to run Arena Pairing. Setup downloads it from Microsoft over HTTPS, verifies its Microsoft digital signature and installs it. Windows may ask for administrator permission.
english.VCRuntimeOpen=Allow Setup to download and install this software under the Microsoft licence terms?
english.VCRuntimeDownloading=Downloading Microsoft Visual C++ Redistributable (x64)…
english.VCRuntimeVerifying=Verifying the Microsoft digital signature…
english.VCRuntimeInstalling=Installing Microsoft Visual C++ Redistributable (x64)…
english.VCRuntimeDeclined=The runtime is required. Install it separately using the official Microsoft link, then run Arena Pairing Setup again.
english.VCRuntimeSilent=The required runtime is missing or outdated. Silent Setup does not download prerequisites without consent. Install the Microsoft runtime first.
english.VCRuntimeDownloadFailed=Download failed or was cancelled. Check your internet connection, then run Setup again, or install the runtime manually.
english.VCRuntimeSignatureFailed=The Microsoft digital signature could not be verified. The downloaded file was not executed.
english.VCRuntimeLaunchFailed=The Microsoft installer could not be started (Windows error %1). Check administrator permission and try again.
english.VCRuntimeInstallFailed=Microsoft runtime installation did not complete successfully (exit code %1). Install it manually or try again.
english.VCRuntimeRestart=Microsoft requires a Windows restart. Restart Windows, then run Arena Pairing Setup again.
english.VCRuntimeStillMissing=The required x64 runtime version is still not detected. Install or update it from Microsoft before continuing.
dutch.VCRuntimeRequired=Arena Pairing vereist Microsoft Visual C++ Redistributable (x64).
dutch.VCRuntimeMinimum=Vereiste minimumversie: %1
dutch.VCRuntimeCurrent=Gedetecteerde geïnstalleerde versie: %1
dutch.VCRuntimeUnknown=niet gedetecteerd
dutch.VCRuntimePublisher=Uitgever: Microsoft Corporation
dutch.VCRuntimeFile=Installatiebestand: VC_redist.x64.exe
dutch.VCRuntimeSize=Downloadgrootte: circa 18 MB (kan variëren)
dutch.VCRuntimeSource=Officiële download: %1
dutch.VCRuntimeDocs=Microsoft-documentatie: %1
dutch.VCRuntimeTerms=Microsoft-licentievoorwaarden: %1
dutch.VCRuntimeExplanation=Deze systeembrede runtime levert de bibliotheken die Arena Pairing nodig heeft. Setup downloadt ze via HTTPS bij Microsoft, controleert de digitale handtekening van Microsoft en installeert ze. Windows kan om administratorstoestemming vragen.
dutch.VCRuntimeOpen=Mag Setup deze software downloaden en installeren onder de Microsoft-licentievoorwaarden?
dutch.VCRuntimeDownloading=Microsoft Visual C++ Redistributable (x64) downloaden…
dutch.VCRuntimeVerifying=Digitale handtekening van Microsoft controleren…
dutch.VCRuntimeInstalling=Microsoft Visual C++ Redistributable (x64) installeren…
dutch.VCRuntimeDeclined=De runtime is vereist. Installeer ze afzonderlijk via de officiële Microsoft-link en start Arena Pairing Setup opnieuw.
dutch.VCRuntimeSilent=De vereiste runtime ontbreekt of is verouderd. Stille installatie downloadt geen vereisten zonder toestemming. Installeer eerst de Microsoft-runtime.
dutch.VCRuntimeDownloadFailed=De download is mislukt of geannuleerd. Controleer je internetverbinding en start Setup opnieuw, of installeer de runtime handmatig.
dutch.VCRuntimeSignatureFailed=De digitale handtekening van Microsoft kon niet worden geverifieerd. Het gedownloade bestand is niet uitgevoerd.
dutch.VCRuntimeLaunchFailed=Het Microsoft-installatieprogramma kon niet worden gestart (Windows-fout %1). Controleer de administratorstoestemming en probeer opnieuw.
dutch.VCRuntimeInstallFailed=De installatie van de Microsoft-runtime is niet geslaagd (afsluitcode %1). Installeer ze handmatig of probeer opnieuw.
dutch.VCRuntimeRestart=Microsoft vereist een herstart van Windows. Herstart Windows en start daarna Arena Pairing Setup opnieuw.
dutch.VCRuntimeStillMissing=De vereiste x64-runtimeversie wordt nog niet gedetecteerd. Installeer of actualiseer ze via Microsoft voordat je verdergaat.
french.VCRuntimeRequired=Arena Pairing nécessite Microsoft Visual C++ Redistributable (x64).
french.VCRuntimeMinimum=Version minimale requise : %1
french.VCRuntimeCurrent=Version installée détectée : %1
french.VCRuntimeUnknown=non détectée
french.VCRuntimePublisher=Éditeur : Microsoft Corporation
french.VCRuntimeFile=Fichier d’installation : VC_redist.x64.exe
french.VCRuntimeSize=Taille du téléchargement : environ 18 Mo (variable)
french.VCRuntimeSource=Téléchargement officiel : %1
french.VCRuntimeDocs=Documentation Microsoft : %1
french.VCRuntimeTerms=Conditions de licence Microsoft : %1
french.VCRuntimeExplanation=Ce composant système fournit les bibliothèques nécessaires à Arena Pairing. Le programme d’installation le télécharge auprès de Microsoft via HTTPS, vérifie sa signature numérique Microsoft et l’installe. Windows peut demander des droits administrateur.
french.VCRuntimeOpen=Autorisez-vous le téléchargement et l’installation de ce logiciel selon les conditions de licence Microsoft ?
french.VCRuntimeDownloading=Téléchargement de Microsoft Visual C++ Redistributable (x64)…
french.VCRuntimeVerifying=Vérification de la signature numérique Microsoft…
french.VCRuntimeInstalling=Installation de Microsoft Visual C++ Redistributable (x64)…
french.VCRuntimeDeclined=Ce composant est indispensable. Installez-le séparément via le lien officiel Microsoft, puis relancez l’installation d’Arena Pairing.
french.VCRuntimeSilent=Le composant requis est absent ou obsolète. L’installation silencieuse ne télécharge rien sans consentement. Installez d’abord le composant Microsoft.
french.VCRuntimeDownloadFailed=Le téléchargement a échoué ou a été annulé. Vérifiez la connexion Internet et relancez l’installation, ou installez le composant manuellement.
french.VCRuntimeSignatureFailed=La signature numérique Microsoft n’a pas pu être vérifiée. Le fichier téléchargé n’a pas été exécuté.
french.VCRuntimeLaunchFailed=Impossible de lancer le programme d’installation Microsoft (erreur Windows %1). Vérifiez les droits administrateur et réessayez.
french.VCRuntimeInstallFailed=L’installation du composant Microsoft a échoué (code de sortie %1). Installez-le manuellement ou réessayez.
french.VCRuntimeRestart=Microsoft exige un redémarrage de Windows. Redémarrez Windows, puis relancez l’installation d’Arena Pairing.
french.VCRuntimeStillMissing=La version x64 requise n’est toujours pas détectée. Installez-la ou mettez-la à jour auprès de Microsoft avant de continuer.
german.VCRuntimeRequired=Arena Pairing benötigt Microsoft Visual C++ Redistributable (x64).
german.VCRuntimeMinimum=Erforderliche Mindestversion: %1
german.VCRuntimeCurrent=Erkannte installierte Version: %1
german.VCRuntimeUnknown=nicht erkannt
german.VCRuntimePublisher=Herausgeber: Microsoft Corporation
german.VCRuntimeFile=Installationsdatei: VC_redist.x64.exe
german.VCRuntimeSize=Downloadgröße: ca. 18 MB (kann variieren)
german.VCRuntimeSource=Offizieller Download: %1
german.VCRuntimeDocs=Microsoft-Dokumentation: %1
german.VCRuntimeTerms=Microsoft-Lizenzbedingungen: %1
german.VCRuntimeExplanation=Diese systemweite Laufzeit stellt die für Arena Pairing benötigten Bibliotheken bereit. Setup lädt sie über HTTPS von Microsoft herunter, prüft die digitale Microsoft-Signatur und installiert sie. Windows kann Administratorrechte anfordern.
german.VCRuntimeOpen=Darf Setup diese Software gemäß den Microsoft-Lizenzbedingungen herunterladen und installieren?
german.VCRuntimeDownloading=Microsoft Visual C++ Redistributable (x64) wird heruntergeladen…
german.VCRuntimeVerifying=Digitale Microsoft-Signatur wird geprüft…
german.VCRuntimeInstalling=Microsoft Visual C++ Redistributable (x64) wird installiert…
german.VCRuntimeDeclined=Die Laufzeit ist erforderlich. Installieren Sie sie separat über den offiziellen Microsoft-Link und starten Sie Arena Pairing Setup erneut.
german.VCRuntimeSilent=Die erforderliche Laufzeit fehlt oder ist veraltet. Die unbeaufsichtigte Installation lädt keine Voraussetzungen ohne Zustimmung herunter. Installieren Sie zuerst die Microsoft-Laufzeit.
german.VCRuntimeDownloadFailed=Der Download ist fehlgeschlagen oder wurde abgebrochen. Prüfen Sie die Internetverbindung und starten Sie Setup erneut, oder installieren Sie die Laufzeit manuell.
german.VCRuntimeSignatureFailed=Die digitale Microsoft-Signatur konnte nicht überprüft werden. Die heruntergeladene Datei wurde nicht ausgeführt.
german.VCRuntimeLaunchFailed=Das Microsoft-Installationsprogramm konnte nicht gestartet werden (Windows-Fehler %1). Prüfen Sie die Administratorrechte und versuchen Sie es erneut.
german.VCRuntimeInstallFailed=Die Installation der Microsoft-Laufzeit ist fehlgeschlagen (Exitcode %1). Installieren Sie sie manuell oder versuchen Sie es erneut.
german.VCRuntimeRestart=Microsoft verlangt einen Windows-Neustart. Starten Sie Windows und anschließend Arena Pairing Setup erneut.
german.VCRuntimeStillMissing=Die erforderliche x64-Laufzeitversion wird weiterhin nicht erkannt. Installieren oder aktualisieren Sie sie über Microsoft, bevor Sie fortfahren.
spanish.VCRuntimeRequired=Arena Pairing requiere Microsoft Visual C++ Redistributable (x64).
spanish.VCRuntimeMinimum=Versión mínima requerida: %1
spanish.VCRuntimeCurrent=Versión instalada detectada: %1
spanish.VCRuntimeUnknown=no detectada
spanish.VCRuntimePublisher=Editor: Microsoft Corporation
spanish.VCRuntimeFile=Archivo de instalación: VC_redist.x64.exe
spanish.VCRuntimeSize=Tamaño de descarga: unos 18 MB (puede variar)
spanish.VCRuntimeSource=Descarga oficial: %1
spanish.VCRuntimeDocs=Documentación de Microsoft: %1
spanish.VCRuntimeTerms=Términos de licencia de Microsoft: %1
spanish.VCRuntimeExplanation=Este componente del sistema proporciona las bibliotecas necesarias para Arena Pairing. El instalador lo descarga de Microsoft mediante HTTPS, comprueba su firma digital de Microsoft y lo instala. Windows puede solicitar permisos de administrador.
spanish.VCRuntimeOpen=¿Autoriza la descarga e instalación de este software según los términos de licencia de Microsoft?
spanish.VCRuntimeDownloading=Descargando Microsoft Visual C++ Redistributable (x64)…
spanish.VCRuntimeVerifying=Comprobando la firma digital de Microsoft…
spanish.VCRuntimeInstalling=Instalando Microsoft Visual C++ Redistributable (x64)…
spanish.VCRuntimeDeclined=El componente es necesario. Instálelo por separado mediante el enlace oficial de Microsoft y vuelva a iniciar el instalador de Arena Pairing.
spanish.VCRuntimeSilent=El componente requerido no está instalado o está desactualizado. La instalación silenciosa no descarga requisitos sin consentimiento. Instale primero el componente de Microsoft.
spanish.VCRuntimeDownloadFailed=La descarga ha fallado o se ha cancelado. Compruebe la conexión a Internet y vuelva a iniciar el instalador, o instale el componente manualmente.
spanish.VCRuntimeSignatureFailed=No se ha podido verificar la firma digital de Microsoft. El archivo descargado no se ha ejecutado.
spanish.VCRuntimeLaunchFailed=No se ha podido iniciar el instalador de Microsoft (error de Windows %1). Compruebe los permisos de administrador y vuelva a intentarlo.
spanish.VCRuntimeInstallFailed=La instalación del componente de Microsoft no se ha completado correctamente (código de salida %1). Instálelo manualmente o vuelva a intentarlo.
spanish.VCRuntimeRestart=Microsoft requiere reiniciar Windows. Reinicie Windows y vuelva a iniciar el instalador de Arena Pairing.
spanish.VCRuntimeStillMissing=Todavía no se detecta la versión x64 requerida. Instálela o actualícela desde Microsoft antes de continuar.
[Files]
Source: "dist\ArenaPairing\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[InstallDelete]
; Only exact, reviewed retired payload files. No wildcards or directory deletion.
; No retired payload files are currently known for the supported baseline.
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked
[Icons]
Name: "{group}\Arena Pairing"; Filename: "{app}\ArenaPairing.exe"; WorkingDir: "{userdocs}"
Name: "{autodesktop}\Arena Pairing"; Filename: "{app}\ArenaPairing.exe"; WorkingDir: "{userdocs}"; Tasks: desktopicon
[Run]
Filename: "{app}\ArenaPairing.exe"; Description: "{cm:LaunchProgram,Arena Pairing}"; WorkingDir: "{userdocs}"; Flags: nowait postinstall skipifsilent

[Code]
const
  RuntimeURL = 'https://aka.ms/vc14/vc_redist.x64.exe';
  RuntimeDocs = 'https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist';
  RuntimeTerms = 'https://aka.ms/VCRedistLicense';
  RuntimeFile = 'VC_redist.x64.exe';

var
  DownloadPage: TDownloadWizardPage;
  RuntimeProgress: TOutputProgressWizardPage;

function ReadVCRuntimeVersion: String;
var
  Installed: Cardinal;
  CurrentText: String;
  Current: Int64;
begin
  Result := '';
  if not IsWin64 then Exit;
  if not RegQueryDWordValue(HKLM64,
    'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
    'Installed', Installed) then Exit;
  if Installed <> 1 then Exit;
  if not RegQueryStringValue(HKLM64,
    'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
    'Version', CurrentText) then Exit;
  if Copy(CurrentText, 1, 1) = 'v' then Delete(CurrentText, 1, 1);
  if not StrToVersion(CurrentText, Current) then Exit;
  Result := CurrentText;
end;

function HasRequiredVCRuntime: Boolean;
var
  Current, Required: Int64;
begin
  Result := False;
  if not StrToVersion(ReadVCRuntimeVersion, Current) then Exit;
  if not StrToVersion('{#MinVCRuntime}', Required) then Exit;
  Result := ComparePackedVersion(Current, Required) >= 0;
end;

function RuntimeConsentText: String;
var
  Current: String;
begin
  Current := ReadVCRuntimeVersion;
  if Current = '' then Current := CustomMessage('VCRuntimeUnknown');
  Result := CustomMessage('VCRuntimeRequired') + #13#10 + #13#10 +
    FmtMessage(CustomMessage('VCRuntimeMinimum'), ['{#MinVCRuntime}']) + #13#10 +
    FmtMessage(CustomMessage('VCRuntimeCurrent'), [Current]) + #13#10 +
    CustomMessage('VCRuntimePublisher') + #13#10 +
    CustomMessage('VCRuntimeFile') + #13#10 +
    CustomMessage('VCRuntimeSize') + #13#10 + #13#10 +
    FmtMessage(CustomMessage('VCRuntimeSource'), [RuntimeURL]) + #13#10 +
    FmtMessage(CustomMessage('VCRuntimeDocs'), [RuntimeDocs]) + #13#10 +
    FmtMessage(CustomMessage('VCRuntimeTerms'), [RuntimeTerms]) + #13#10 + #13#10 +
    CustomMessage('VCRuntimeExplanation') + #13#10 + #13#10 +
    CustomMessage('VCRuntimeOpen');
end;

procedure InitializeWizard;
begin
  Log('Arena Pairing installer language: ' + ActiveLanguage);
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing),
    CustomMessage('VCRuntimeDownloading'), nil);
  RuntimeProgress := CreateOutputProgressPage(SetupMessage(msgWizardPreparing),
    'Microsoft Visual C++ Redistributable (x64)');
end;

function VerifyMicrosoftSignature(const Filename: String): Boolean;
var
  QuotedPath, Command: String;
  ExitCode: Integer;
begin
  Result := False;
  // Use Windows PowerShell's Authenticode validation, without user profiles.
  // The URL is rolling, so a fixed SHA-256 would become stale. Fail closed
  // unless Windows validates the signature AND the signer is Microsoft.
  QuotedPath := Filename;
  StringChangeEx(QuotedPath, #39, #39#39, True);
  Command := '-NoLogo -NoProfile -NonInteractive -Command "' +
    '$ErrorActionPreference = ''Stop''; ' +
    '$s = Get-AuthenticodeSignature -LiteralPath ''' + QuotedPath + '''; ' +
    'if ($s.Status -eq ''Valid'' -and $s.SignerCertificate -and ' +
    '$s.SignerCertificate.GetNameInfo(''SimpleName'', $false) -eq ''Microsoft Corporation'' -and ' +
    '$s.SignerCertificate.Subject -match ''(^|,\s*)O=Microsoft Corporation(,|$)'') ' +
    '{ exit 0 }; exit 1"';
  if Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    Command, '', SW_HIDE, ewWaitUntilTerminated, ExitCode) then
    Result := ExitCode = 0;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Filename: String;
  ExitCode: Integer;
begin
  Result := '';
  if HasRequiredVCRuntime then Exit;
  Log('Microsoft Visual C++ x64 runtime is missing or too old.');
  // A silent installation must never imply consent to third-party downloads.
  if WizardSilent then begin
    Result := CustomMessage('VCRuntimeSilent') + #13#10 + RuntimeURL;
    Exit;
  end;
  if SuppressibleMsgBox(RuntimeConsentText, mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) <> IDYES then begin
    Result := CustomMessage('VCRuntimeDeclined') + #13#10 + RuntimeURL;
    Exit;
  end;
  Filename := ExpandConstant('{tmp}\') + RuntimeFile;
  try
    DownloadPage.Clear;
    DownloadPage.Add(RuntimeURL, RuntimeFile, '');
    DownloadPage.Show;
    try
      try
        DownloadPage.Download;
      except
        Log('Runtime download: ' + GetExceptionMessage);
        Result := CustomMessage('VCRuntimeDownloadFailed') + #13#10 + RuntimeURL;
        Exit;
      end;
    finally
      DownloadPage.Hide;
    end;
    RuntimeProgress.Show;
    try
      RuntimeProgress.SetText(CustomMessage('VCRuntimeVerifying'), '');
      RuntimeProgress.SetProgress(0, 2);
      if not VerifyMicrosoftSignature(Filename) then begin
        Result := CustomMessage('VCRuntimeSignatureFailed') + #13#10 + RuntimeURL;
        Exit;
      end;
      RuntimeProgress.SetText(CustomMessage('VCRuntimeInstalling'), '');
      RuntimeProgress.SetProgress(1, 2);
      // Arena itself remains per-user. Only the Microsoft system installer
      // requests elevation; wait for its exit code before continuing.
      if not ShellExec('runas', Filename, '/install /passive /norestart',
        '', SW_SHOWNORMAL, ewWaitUntilTerminated, ExitCode) then begin
        Result := FmtMessage(CustomMessage('VCRuntimeLaunchFailed'), [IntToStr(ExitCode)]);
        Exit;
      end;
      Log('Microsoft runtime installer exit code: ' + IntToStr(ExitCode));
      if (ExitCode = 3010) or (ExitCode = 1641) then begin
        NeedsRestart := True;
        Result := CustomMessage('VCRuntimeRestart');
        Exit;
      end;
      if ExitCode <> 0 then begin
        Result := FmtMessage(CustomMessage('VCRuntimeInstallFailed'), [IntToStr(ExitCode)]) + #13#10 + RuntimeURL;
        Exit;
      end;
      if not HasRequiredVCRuntime then begin
        Result := CustomMessage('VCRuntimeStillMissing') + #13#10 + RuntimeURL;
        Exit;
      end;
      RuntimeProgress.SetProgress(2, 2);
    finally
      RuntimeProgress.Hide;
    end;
  finally
    if FileExists(Filename) then
      if not DeleteFile(Filename) then Log('Runtime temporary file will be cleaned up by Setup.');
  end;
end;
