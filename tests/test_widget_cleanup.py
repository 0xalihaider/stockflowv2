"""A test's widgets are destroyed when it ends, not saved up for the next test that waits (see conftest.py).

The check needs two tests in order in one process, which pytest-xdist does not promise. So the outer test runs the two
inner ones in their own pytest; `inner_*` is not collected otherwise.
"""

import subprocess
import sys

import shiboken6
from PySide6.QtWidgets import QWidget

_left: list[QWidget] = []


def inner_a_test_leaves_a_widget_that_is_still_referenced(qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    _left.append(widget)


def inner_that_widget_is_destroyed_before_the_next_test():
    assert not shiboken6.isValid(_left[0])


def test_a_tests_widgets_are_destroyed_before_the_next_test():
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:randomly", "-o", "python_functions=inner_*", __file__]
    run = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert run.returncode == 0 and "2 passed" in run.stdout, run.stdout + run.stderr
