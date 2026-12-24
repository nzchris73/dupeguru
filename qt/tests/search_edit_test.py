import os

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from qt.search_edit import SearchEdit


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    yield app


def test_search_edit_can_be_created_and_cleared(qapp):
    edit = SearchEdit()
    edit.show()
    changes = []
    edit.searchChanged.connect(lambda: changes.append(edit.text()))

    edit.setText("duplicate")
    assert edit._clearButton.isVisible()
    QTest.mouseClick(edit._clearButton, Qt.MouseButton.LeftButton)

    assert edit.text() == ""
    assert not edit._clearButton.isVisible()
    assert changes == [""]
    edit.close()
