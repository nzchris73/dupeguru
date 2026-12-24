import os
from types import SimpleNamespace

import pytest
from PyQt6.QtCore import QItemSelectionModel, QModelIndex, QObject, Qt, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QFileDialog

from core.tests.base import DupeGuru
from qt.directories_dialog import DirectoriesDialog
from qt.recent import Recent


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def dialog(qapp):
    class App(QObject):
        willSavePrefs = pyqtSignal()
        NAME = "dupeGuru"
        use_tabs = False
        resultWindow = None

        def __init__(self):
            super().__init__()
            self.model = DupeGuru()
            self.model.directory_tree.connect()
            self.prefs = SimpleNamespace(
                recentFolders=[],
                recentResults=[],
                directoriesWindowRect=None,
                use_native_dialogs=True,
                get_scan_type=lambda mode: self.model.SCANNER_CLASS.get_scan_options()[0].scan_type,
            )
            self.recentResults = Recent(self, "recentResults")
            for name in (
                "Preferences",
                "ClearCache",
                "Quit",
                "DirectoriesWindow",
                "IgnoreList",
                "ExcludeList",
                "ShowHelp",
                "OpenDebugLog",
                "About",
            ):
                setattr(self, "action" + name, QAction(self))

        def _update_options(self):
            pass

        def showResultsWindow(self):
            pass

    app = App()
    window = DirectoriesDialog(app)
    yield window
    window.deleteLater()


@pytest.mark.parametrize("native", [True, False])
def test_add_and_remove_folder(dialog, tmp_path, monkeypatch, native):
    dialog.app.prefs.use_native_dialogs = native
    folder = str(tmp_path)

    def accept(file_dialog):
        assert file_dialog.fileMode() == QFileDialog.FileMode.Directory
        assert file_dialog.testOption(QFileDialog.Option.ShowDirsOnly)
        assert file_dialog.testOption(QFileDialog.Option.DontUseNativeDialog) is not native
        return 1

    monkeypatch.setattr(QFileDialog, "exec", accept)
    monkeypatch.setattr(QFileDialog, "selectedFiles", lambda self: [folder])

    assert not dialog.removeFolderButton.isEnabled()
    QTest.mouseClick(dialog.addFolderButton, Qt.MouseButton.LeftButton)
    assert list(dialog.app.model.directories) == [tmp_path]
    assert dialog.recentFolders._items == [folder]

    index = dialog.directoriesModel.index(0, 0, QModelIndex())
    dialog.treeView.selectionModel().select(
        index, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows
    )
    assert dialog.removeFolderButton.isEnabled()
    QTest.mouseClick(dialog.removeFolderButton, Qt.MouseButton.LeftButton)
    assert list(dialog.app.model.directories) == []
    assert not dialog.app.model.directory_tree.selected_nodes
    assert not dialog.removeFolderButton.isEnabled()


def test_cancel_add_folder(dialog, monkeypatch):
    monkeypatch.setattr(QFileDialog, "exec", lambda self: 0)
    QTest.mouseClick(dialog.addFolderButton, Qt.MouseButton.LeftButton)
    assert not list(dialog.app.model.directories)
    assert dialog.recentFolders.isEmpty()


def test_adding_another_folder_clears_stale_selection(dialog, tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    dialog.app.model.add_directory(str(first))
    index = dialog.directoriesModel.index(0, 0, QModelIndex())
    dialog.treeView.selectionModel().select(
        index, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows
    )
    assert dialog.removeFolderButton.isEnabled()

    dialog.app.model.add_directory(str(second))
    assert not dialog.app.model.directory_tree.selected_nodes
    assert not dialog.removeFolderButton.isEnabled()
    assert list(dialog.app.model.directories) == [first, second]
