from PyInstaller.utils.hooks import collect_submodules
# -*- mode: python ; coding: utf-8 -*-
a = Analysis(
    ['..\\run_bestiptv.py'],
    pathex=['..'],
    datas=[('..\\bestiptv\\assets', 'bestiptv\\assets')],
    hiddenimports=['vlc', 'PySide6.QtMultimedia', 'PySide6.QtNetwork'],
    excludes=['tkinter', 'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets', 'PySide6.Qt3DCore',
              'PySide6.QtQuick', 'PySide6.QtQml', 'PySide6.QtPdf', 'PySide6.QtCharts', 'PySide6.QtDataVisualization',
              'PySide6.QtBluetooth', 'PySide6.QtSql', 'PySide6.QtTest', 'PySide6.QtDesigner'],
    noarchive=False,
)

# --- не тащить в установщик лишнее (≈ −40 МБ): программе не нужны QML/Quick (их тянул плагин
# экранной клавиатуры), программный OpenGL, SVG, лишние платформы, стили, форматы картинок и
# переводы Qt на языки, которых нет в программе.
import os
DROP_FILES = {
    'opengl32sw.dll', 'qt6quick.dll', 'qt6qml.dll', 'qt6qmlmodels.dll', 'qt6qmlmeta.dll', 'qt6qmlworkerscript.dll',
    'qt6opengl.dll', 'qt6virtualkeyboard.dll', 'qt6svg.dll', 'qt6pdf.dll',
    'qtvirtualkeyboardplugin.dll', 'qsvgicon.dll', 'qsvg.dll', 'qdirect2d.dll', 'qminimal.dll', 'qoffscreen.dll',
    'qmodernwindowsstyle.dll', 'qtuiotouchplugin.dll', 'qicns.dll', 'qtga.dll', 'qtiff.dll', 'qwbmp.dll',
}
KEEP_QM = ('_ru.qm', '_en.qm', '_fr.qm', '_de.qm', '_nl.qm', '_es.qm', '_uk.qm')


def _keep(entry):
    dest = entry[0].replace('\\', '/').lower()
    name = os.path.basename(dest)
    if name in DROP_FILES:
        return False
    if '/translations/' in dest and dest.endswith('.qm'):
        return name.startswith('qtbase') and name.endswith(KEEP_QM)
    return True


a.binaries = [e for e in a.binaries if _keep(e)]
a.datas = [e for e in a.datas if _keep(e)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='BestIPTV', console=False,
          icon='..\\bestiptv\\assets\\icon.ico', version='version.txt', upx=False)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name='BestIPTV')
