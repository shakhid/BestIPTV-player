Unicode true
Target amd64-unicode
!include "MUI2.nsh"
!include "x64.nsh"

!define APPNAME "Best IPTV"
!define EXENAME "BestIPTV.exe"
!define VERSION "1.2.1"
!define PUBLISHER "Best IPTV"
!define UNINSTKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\BestIPTV"
!ifndef ICON
  !define ICON "..\bestiptv\assets\icon.ico"
!endif
!ifndef DIST
  !define DIST "dist\BestIPTV"
!endif

; ярлык удаления назван на языке установки — убираем все варианты
!macro DEL_LINKS NAME
  Delete "$DESKTOP\${NAME}.lnk"
  Delete "$SMPROGRAMS\${NAME}\${NAME}.lnk"
  Delete "$SMPROGRAMS\${NAME}\Удалить ${NAME}.lnk"
  Delete "$SMPROGRAMS\${NAME}\Uninstall ${NAME}.lnk"
  Delete "$SMPROGRAMS\${NAME}\Désinstaller ${NAME}.lnk"
  Delete "$SMPROGRAMS\${NAME}\${NAME} deinstallieren.lnk"
  Delete "$SMPROGRAMS\${NAME}\${NAME} verwijderen.lnk"
  RMDir "$SMPROGRAMS\${NAME}"
!macroend

Name "${APPNAME} ${VERSION}"
OutFile "BestIPTV-Setup-${VERSION}.exe"
InstallDir "$PROGRAMFILES64\${APPNAME}"
InstallDirRegKey HKLM "Software\BestIPTV" "InstallDir"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
SetCompressorDictSize 64
BrandingText "${APPNAME} ${VERSION}"

VIProductVersion "1.2.1.0"
VIAddVersionKey "ProductName" "${APPNAME}"
VIAddVersionKey "FileDescription" "${APPNAME} Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "${PUBLISHER}"

!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_ABORTWARNING
!define MUI_WELCOMEFINISHPAGE_BITMAP "wizard.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "wizard.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "header.bmp"
!define MUI_FINISHPAGE_RUN "$INSTDIR\${EXENAME}"
; текст последней страницы: обычный + строка, если VLC не скачался
!define MUI_FINISHPAGE_TEXT "$(MUI_TEXT_FINISH_INFO_TEXT)$VlcNote"
!define MUI_FINISHPAGE_TEXT_LARGE
; описание компонента — под списком: список шире, названия не обрезаются
!define MUI_COMPONENTSPAGE_SMALLDESC
; подсказка над списком — видна сразу, без наведения мыши
!define MUI_COMPONENTSPAGE_TEXT_TOP "$(COMP_TOP)"
!define MUI_FINISHPAGE_RUN_TEXT "$(RUN_APP)"
; язык установщика запоминается (и используется при удалении)
!define MUI_LANGDLL_REGISTRY_ROOT "HKLM"
!define MUI_LANGDLL_REGISTRY_KEY "Software\BestIPTV"
!define MUI_LANGDLL_REGISTRY_VALUENAME "InstallerLanguage"
!define MUI_LANGDLL_ALLLANGUAGES

Var VlcNote
Var VlcHave
Var LangCode

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Russian"
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "French"
!insertmacro MUI_LANGUAGE "German"
!insertmacro MUI_LANGUAGE "Dutch"
!insertmacro MUI_RESERVEFILE_LANGDLL

LangString RUN_APP ${LANG_RUSSIAN} "Запустить ${APPNAME}"
LangString RUN_APP ${LANG_ENGLISH} "Run ${APPNAME}"
LangString RUN_APP ${LANG_FRENCH} "Lancer ${APPNAME}"
LangString RUN_APP ${LANG_GERMAN} "${APPNAME} starten"
LangString RUN_APP ${LANG_DUTCH} "${APPNAME} starten"
LangString NEED_X64 ${LANG_RUSSIAN} "${APPNAME} работает только в 64-битной Windows 10/11."
LangString NEED_X64 ${LANG_ENGLISH} "${APPNAME} requires 64-bit Windows 10/11."
LangString NEED_X64 ${LANG_FRENCH} "${APPNAME} nécessite Windows 10/11 64 bits."
LangString NEED_X64 ${LANG_GERMAN} "${APPNAME} benötigt Windows 10/11 (64 Bit)."
LangString NEED_X64 ${LANG_DUTCH} "${APPNAME} vereist 64-bits Windows 10/11."
LangString SEC_MAIN ${LANG_RUSSIAN} "${APPNAME} (обязательно)"
LangString SEC_MAIN ${LANG_ENGLISH} "${APPNAME} (required)"
LangString SEC_MAIN ${LANG_FRENCH} "${APPNAME} (obligatoire)"
LangString SEC_MAIN ${LANG_GERMAN} "${APPNAME} (erforderlich)"
LangString SEC_MAIN ${LANG_DUTCH} "${APPNAME} (vereist)"
LangString SEC_DESKTOP ${LANG_RUSSIAN} "Ярлык на рабочем столе"
LangString SEC_DESKTOP ${LANG_ENGLISH} "Desktop shortcut"
LangString SEC_DESKTOP ${LANG_FRENCH} "Raccourci sur le bureau"
LangString SEC_DESKTOP ${LANG_GERMAN} "Desktop-Verknüpfung"
LangString SEC_DESKTOP ${LANG_DUTCH} "Snelkoppeling op het bureaublad"
LangString SEC_VLC ${LANG_RUSSIAN} "Встроенный VLC (≈40 МБ) — для 4K-каналов"
LangString SEC_VLC ${LANG_ENGLISH} "Built-in VLC (≈40 MB) — for 4K channels"
LangString SEC_VLC ${LANG_FRENCH} "VLC intégré (≈40 Mo) — pour les chaînes 4K"
LangString SEC_VLC ${LANG_GERMAN} "Integriertes VLC (≈40 MB) — für 4K-Sender"
LangString SEC_VLC ${LANG_DUTCH} "Ingebouwde VLC (≈40 MB) — voor 4K-zenders"
LangString SEC_VLC_HAVE ${LANG_RUSSIAN} "Встроенный VLC — не нужен (в Windows есть VLC $VlcHave)"
LangString SEC_VLC_HAVE ${LANG_ENGLISH} "Built-in VLC — not needed: VLC $VlcHave is installed in Windows"
LangString SEC_VLC_HAVE ${LANG_FRENCH} "VLC intégré — inutile : VLC $VlcHave est installé dans Windows"
LangString SEC_VLC_HAVE ${LANG_GERMAN} "Integriertes VLC — nicht nötig: VLC $VlcHave ist in Windows installiert"
LangString SEC_VLC_HAVE ${LANG_DUTCH} "Ingebouwde VLC — niet nodig: VLC $VlcHave is in Windows geïnstalleerd"
LangString DESC_VLC ${LANG_RUSSIAN} "Рекомендуется для 4K: с VLC 4K/HDR-каналы и тяжёлые потоки идут плавно, открывается больше форматов. Скачивается с videolan.org (≈40 МБ) и проверяется. Не отмечено — программа предложит скачать VLC сама; не нужен, если VLC уже установлен в Windows."
LangString DESC_VLC ${LANG_ENGLISH} "Recommended for 4K: with VLC, 4K/HDR channels and heavy streams play smoothly, and more formats open. Downloaded from videolan.org (≈40 MB) and verified. If unticked, the app will offer to download VLC itself; not needed if VLC is already installed in Windows."
LangString DESC_VLC ${LANG_FRENCH} "Recommandé pour la 4K : avec VLC, les chaînes 4K/HDR et les flux lourds sont fluides et plus de formats s'ouvrent. Téléchargé depuis videolan.org (≈40 Mo) et vérifié. Non coché — l'application proposera de télécharger VLC ; inutile si VLC est déjà installé."
LangString DESC_VLC ${LANG_GERMAN} "Empfohlen für 4K: mit VLC laufen 4K/HDR-Sender und schwere Streams flüssig, mehr Formate werden geöffnet. Wird von videolan.org geladen (≈40 MB) und geprüft. Nicht gewählt — das Programm bietet das Laden selbst an; nicht nötig, wenn VLC installiert ist."
LangString DESC_VLC ${LANG_DUTCH} "Aanbevolen voor 4K: met VLC spelen 4K/HDR-zenders en zware streams vloeiend af en openen meer formaten. Gedownload van videolan.org (≈40 MB) en gecontroleerd. Niet aangevinkt — het programma biedt het zelf aan; niet nodig als VLC al is geïnstalleerd."
LangString VLC_DOWNLOADING ${LANG_RUSSIAN} "Загрузка встроенного VLC с videolan.org…"
LangString VLC_DOWNLOADING ${LANG_ENGLISH} "Downloading built-in VLC from videolan.org…"
LangString VLC_DOWNLOADING ${LANG_FRENCH} "Téléchargement du VLC intégré depuis videolan.org…"
LangString VLC_DOWNLOADING ${LANG_GERMAN} "Integriertes VLC wird von videolan.org geladen…"
LangString VLC_DOWNLOADING ${LANG_DUTCH} "Ingebouwde VLC downloaden van videolan.org…"
LangString VLC_FAILED ${LANG_RUSSIAN} "VLC не скачался — программа скачает его сама при запуске."
LangString VLC_FAILED ${LANG_ENGLISH} "VLC was not downloaded — the app will download it itself on start."
LangString VLC_FAILED ${LANG_FRENCH} "VLC n'a pas été téléchargé — l'application le téléchargera au démarrage."
LangString VLC_FAILED ${LANG_GERMAN} "VLC wurde nicht geladen — das Programm lädt es beim Start selbst."
LangString VLC_FAILED ${LANG_DUTCH} "VLC is niet gedownload — het programma downloadt het zelf bij het starten."
LangString COMP_TOP ${LANG_RUSSIAN} "Совет: отметьте «Встроенный VLC», если смотрите 4K-каналы — с VLC они и другие тяжёлые потоки идут плавно, без подвисаний. Нажмите «Установить», чтобы установить программу."
LangString COMP_TOP ${LANG_ENGLISH} "Tip: tick “Built-in VLC” if you watch 4K channels — with VLC they and other heavy streams play smoothly, without stutter. Click Install to start the installation."
LangString COMP_TOP ${LANG_FRENCH} "Conseil : cochez « VLC intégré » si vous regardez des chaînes 4K — avec VLC, elles et les autres flux lourds sont fluides. Cliquez sur Installer pour commencer."
LangString COMP_TOP ${LANG_GERMAN} "Tipp: Wählen Sie „Integriertes VLC“, wenn Sie 4K-Sender schauen — mit VLC laufen sie und andere schwere Streams flüssig. Klicken Sie auf Installieren."
LangString COMP_TOP ${LANG_DUTCH} "Tip: vink ‘Ingebouwde VLC’ aan als u 4K-zenders kijkt — met VLC spelen die en andere zware streams vloeiend af. Klik op Installeren."
LangString SEC_EPG ${LANG_RUSSIAN} "Рекомендуемые сторонние EPG (epg.one, iptvx.one)"
LangString SEC_EPG ${LANG_ENGLISH} "Recommended third-party EPG (epg.one, iptvx.one)"
LangString SEC_EPG ${LANG_FRENCH} "EPG tiers recommandés (epg.one, iptvx.one)"
LangString SEC_EPG ${LANG_GERMAN} "Empfohlene Fremd-EPG (epg.one, iptvx.one)"
LangString SEC_EPG ${LANG_DUTCH} "Aanbevolen externe EPG (epg.one, iptvx.one)"
LangString DESC_EPG ${LANG_RUSSIAN} "Добавит в программу два источника телепрограммы XMLTV (http://epg.one/epg2.xml.gz и https://iptvx.one/EPG): они дополняют программу из плейлиста для каналов, у которых её нет. Источники можно изменить в «Настройки → Сторонний EPG»."
LangString DESC_EPG ${LANG_ENGLISH} "Adds two XMLTV guide sources (http://epg.one/epg2.xml.gz and https://iptvx.one/EPG): they complement the playlist guide for channels that have none. You can change the sources in Settings → Third-party EPG."
LangString DESC_EPG ${LANG_FRENCH} "Ajoute deux sources de guide XMLTV (http://epg.one/epg2.xml.gz et https://iptvx.one/EPG) : elles complètent le guide de la playlist pour les chaînes qui n’en ont pas. Modifiable dans Paramètres → EPG tiers."
LangString DESC_EPG ${LANG_GERMAN} "Fügt zwei XMLTV-Programmquellen (http://epg.one/epg2.xml.gz und https://iptvx.one/EPG) hinzu: Sie ergänzen das Programm der Playlist für Sender ohne Programm. Änderbar unter Einstellungen → Fremd-EPG."
LangString DESC_EPG ${LANG_DUTCH} "Voegt twee XMLTV-gidsbronnen (http://epg.one/epg2.xml.gz en https://iptvx.one/EPG) toe: ze vullen de gids van de afspeellijst aan voor zenders zonder gids. Aanpasbaar onder Instellingen → Externe EPG."
LangString UNINSTALL_LNK ${LANG_RUSSIAN} "Удалить ${APPNAME}"
LangString UNINSTALL_LNK ${LANG_ENGLISH} "Uninstall ${APPNAME}"
LangString UNINSTALL_LNK ${LANG_FRENCH} "Désinstaller ${APPNAME}"
LangString UNINSTALL_LNK ${LANG_GERMAN} "${APPNAME} deinstallieren"
LangString UNINSTALL_LNK ${LANG_DUTCH} "${APPNAME} verwijderen"

LangString UN_DELDATA ${LANG_RUSSIAN} "Удалить сохранённые данные ${APPNAME} (настройки, вход, избранное, кэш программы передач)?"
LangString UN_DELDATA ${LANG_ENGLISH} "Delete saved ${APPNAME} data (settings, sign-in, favourites, programme guide cache)?"
LangString UN_DELDATA ${LANG_FRENCH} "Supprimer les données enregistrées de ${APPNAME} (paramètres, connexion, favoris, cache du guide) ?"
LangString UN_DELDATA ${LANG_GERMAN} "Gespeicherte Daten von ${APPNAME} löschen (Einstellungen, Anmeldung, Favoriten, Programmführer-Cache)?"
LangString UN_DELDATA ${LANG_DUTCH} "Opgeslagen gegevens van ${APPNAME} verwijderen (instellingen, aanmelding, favorieten, gidscache)?"

Function un.onInit
  SetRegView 64
  !insertmacro MUI_UNGETLANGUAGE
FunctionEnd

Section "$(SEC_MAIN)" SecMain
  SectionIn RO
  nsExec::Exec 'taskkill /F /IM ${EXENAME}'

  ; при обновлении убрать старую копию библиотек, чтобы не осталось устаревших DLL
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\default_epg.txt"        ; метка прошлой установки: без галочки EPG не добавляются
  SetOutPath "$INSTDIR"
  File /r "${DIST}\*.*"
  File "/oname=icon.ico" "${ICON}"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKLM "Software\BestIPTV" "InstallDir" "$INSTDIR"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${UNINSTKEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayIcon" "$INSTDIR\${EXENAME}"
  WriteRegStr HKLM "${UNINSTKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINSTKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoRepair" 1
  SetShellVarContext all
  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\${EXENAME}" "" "$INSTDIR\${EXENAME}" 0
  CreateShortcut "$SMPROGRAMS\${APPNAME}\$(UNINSTALL_LNK).lnk" "$INSTDIR\Uninstall.exe"
SectionEnd

Section "$(SEC_DESKTOP)" SecDesktop
  SetShellVarContext all
  CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\${EXENAME}" "" "$INSTDIR\${EXENAME}" 0
SectionEnd

Section /o "$(SEC_EPG)" SecEpg
  ; программа при запуске добавит эти ссылки в «Сторонний EPG» (один раз на установку)
  FileOpen $0 "$INSTDIR\default_epg.txt" w
  FileWrite $0 "# Best IPTV: EPG sources added by the installer$\r$\n"
  FileWrite $0 "http://epg.one/epg2.xml.gz$\r$\n"
  FileWrite $0 "https://iptvx.one/EPG$\r$\n"
  FileWrite $0 "off http://epg.it999.ru/edem.xml.gz$\r$\n"     ; выключены — включить галочкой в программе
  FileWrite $0 "off http://epg.it999.ru/ru2.xml.gz$\r$\n"
  FileWrite $0 "off https://epgx.net/epg.xml.gz$\r$\n"
  FileClose $0
SectionEnd

Section /o "$(SEC_VLC)" SecVLC
  AddSize 90000
  ; язык окна загрузки — как у установщика
  StrCpy $LangCode "ru"
  ${If} $LANGUAGE == ${LANG_ENGLISH}
    StrCpy $LangCode "en"
  ${ElseIf} $LANGUAGE == ${LANG_FRENCH}
    StrCpy $LangCode "fr"
  ${ElseIf} $LANGUAGE == ${LANG_GERMAN}
    StrCpy $LangCode "de"
  ${ElseIf} $LANGUAGE == ${LANG_DUTCH}
    StrCpy $LangCode "nl"
  ${EndIf}
  DetailPrint "$(VLC_DOWNLOADING)"
  ; скачивает и проверяет сама программа (та же проверка, что при обновлении VLC)
  SetDetailsPrint none
  ExecWait '"$INSTDIR\${EXENAME}" --install-vlc "$INSTDIR\vlc" --lang $LangCode' $0
  SetDetailsPrint both
  ${If} $0 != 0
    DetailPrint "$(VLC_FAILED)"
    StrCpy $VlcNote "$\r$\n$\r$\n$(VLC_FAILED)"
  ${EndIf}
SectionEnd

; новая иконка программы: Проводник обновляет значки ярлыков и exe сразу, без перезагрузки
Section "-RefreshIcons"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0x1000, p 0, p 0)'
SectionEnd

; (после секций: .onInit обращается к ${SecVLC})
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "$(NEED_X64)"
    Abort
  ${EndIf}
  SetRegView 64
  !insertmacro MUI_LANGDLL_DISPLAY
  StrCpy $VlcNote ""
  ; VLC уже установлен в Windows (тот же ключ HKLM, что проверяет программа) — встроенный не нужен
  ReadRegStr $0 HKLM "Software\VideoLAN\VLC" "InstallDir"
  ${If} $0 == ""
    SetRegView 32
    ReadRegStr $0 HKLM "Software\VideoLAN\VLC" "InstallDir"
    ReadRegStr $VlcHave HKLM "Software\VideoLAN\VLC" "Version"
    SetRegView 64
  ${Else}
    ReadRegStr $VlcHave HKLM "Software\VideoLAN\VLC" "Version"
  ${EndIf}
  ${If} $0 != ""
  ${AndIf} ${FileExists} "$0\libvlc.dll"
    SectionSetFlags ${SecVLC} ${SF_RO}
    SectionSetText ${SecVLC} "$(SEC_VLC_HAVE)"
  ${EndIf}
FunctionEnd

LangString DESC_Main ${LANG_RUSSIAN} "Программа ${APPNAME}."
LangString DESC_Desktop ${LANG_RUSSIAN} "Создать ярлык на рабочем столе."
LangString DESC_Main ${LANG_ENGLISH} "${APPNAME} application."
LangString DESC_Desktop ${LANG_ENGLISH} "Create a desktop shortcut."
LangString DESC_Main ${LANG_FRENCH} "Application ${APPNAME}."
LangString DESC_Desktop ${LANG_FRENCH} "Créer un raccourci sur le bureau."
LangString DESC_Main ${LANG_GERMAN} "Anwendung ${APPNAME}."
LangString DESC_Desktop ${LANG_GERMAN} "Eine Desktop-Verknüpfung erstellen."
LangString DESC_Main ${LANG_DUTCH} "Programma ${APPNAME}."
LangString DESC_Desktop ${LANG_DUTCH} "Een snelkoppeling op het bureaublad maken."
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMain} $(DESC_Main)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} $(DESC_Desktop)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecEpg} $(DESC_EPG)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecVLC} $(DESC_VLC)
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  nsExec::Exec 'taskkill /F /IM ${EXENAME}'
  SetShellVarContext all
  !insertmacro DEL_LINKS "${APPNAME}"
  ; удаляем только свои файлы: если папку установки выбрали неудачно (C:\, D:\Games),
  ; RMDir /r "$INSTDIR" стёр бы чужие данные
  Delete "$INSTDIR\${EXENAME}"
  Delete "$INSTDIR\icon.ico"
  Delete "$INSTDIR\default_epg.txt"
  RMDir /r "$INSTDIR\_internal"
  ; встроенный VLC из установки — только если папку создала Best IPTV (есть её метка)
  ${If} ${FileExists} "$INSTDIR\vlc\bestiptv-vlc.txt"
    RMDir /r "$INSTDIR\vlc"
  ${EndIf}
  RMDir /r "$INSTDIR\vlc.part"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  ; встроенный VLC, скачанный программой (только своя папка)
  SetShellVarContext current
  RMDir /r "$LOCALAPPDATA\BestIPTV\vlc"
  RMDir "$LOCALAPPDATA\BestIPTV"
  ; сохранённые данные (настройки, вход, избранное, кэш) — только если пользователь согласился;
  ; при тихом удалении (обновление поверх прежней версии) данные остаются
  ${If} ${FileExists} "$APPDATA\BestIPTV\*.*"
    MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "$(UN_DELDATA)" /SD IDNO IDNO keep_data
      RMDir /r "$APPDATA\BestIPTV"
      RMDir /r "$LOCALAPPDATA\BestIPTV"
    keep_data:
  ${EndIf}
  SetShellVarContext all
  DeleteRegKey HKLM "${UNINSTKEY}"
  DeleteRegKey HKLM "Software\BestIPTV"
SectionEnd
