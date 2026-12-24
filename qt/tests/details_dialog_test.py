import os
from types import SimpleNamespace

import pytest
from PyQt6.QtCore import QObject, QSettings, Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication, QMainWindow

from qt.preferences import PreferencesBase
from qt.se.details_dialog import DetailsDialog


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.mark.parametrize(
    ("geometry", "expected_area"),
    [
        (None, Qt.DockWidgetArea.BottomDockWidgetArea),
        ([0, 1, Qt.DockWidgetArea.LeftDockWidgetArea.value, 10, 10, 300, 200], Qt.DockWidgetArea.LeftDockWidgetArea),
    ],
)
def test_details_dialog_dock_area(qapp, tmp_path, geometry, expected_area):
    class App(QObject):
        willSavePrefs = pyqtSignal()

    app = App()
    app.model = SimpleNamespace(details_panel=SimpleNamespace(row_count=lambda: 0))
    app.prefs = PreferencesBase()
    app.prefs._settings = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    if geometry is not None:
        app.prefs.set_value("DetailsWindowRect", geometry)

    window = QMainWindow()
    dialog = DetailsDialog(window, app)
    assert dialog.allowedAreas() == Qt.DockWidgetArea.AllDockWidgetAreas
    assert window.dockWidgetArea(dialog) == expected_area

    dialog.setFloating(False)
    app.prefs.saveGeometry("DetailsWindowRect", dialog)
    app.prefs._settings.sync()
    saved = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    assert int(saved.value("DetailsWindowRect")[2]) == expected_area.value

    dialog.setParent(None)
    dialog.deleteLater()
    window.deleteLater()
