"""Keep normal Linux Qt diagnostics, except four known file-dialog warnings."""
from contextlib import contextmanager
import os
import sys

# Exact (category, text) pairs observed with Qt 6.11.3 on Linux. Do not
# suppress other SVG warnings or other messages from the default category.
KNOWN_WARNINGS = frozenset({
    ('qt.svg.draw', 'The requested buffer size is too big, ignoring'),
    ('default', 'Only the C and system collation locales are supported with the POSIX collation implementation'),
    ('default', 'Case insensitive sorting unsupported in the posix collation implementation'),
    ('default', 'Numeric mode unsupported in the posix collation implementation'),
})


@contextmanager
def quiet_qt_warnings():
    """Use the original Qt handler outside Linux or when ARENA_QT_DEBUG=1."""
    if not sys.platform.startswith('linux') or os.environ.get('ARENA_QT_DEBUG') == '1':
        yield
        return
    from PySide6.QtCore import QtMsgType, qFormatLogMessage, qInstallMessageHandler

    previous = None

    def handler(kind, context, message):
        if kind == QtMsgType.QtWarningMsg and (context.category, message) in KNOWN_WARNINGS:
            return
        if previous is not None:
            previous(kind, context, message)
        else:
            # Keep Qt's normal message pattern and leave stderr itself alone.
            # qFormatLogMessage respects QT_MESSAGE_PATTERN.
            line = qFormatLogMessage(kind, context, message)
            if line:
                try:
                    sys.stderr.write(line + '\n')
                    sys.stderr.flush()
                except (AttributeError, OSError, ValueError):
                    # A closed/replaced Python stream must not make a Qt
                    # callback raise; use the original file descriptor if possible.
                    try:
                        os.write(2, (line + '\n').encode('utf-8', errors='backslashreplace'))
                    except OSError:
                        pass

    previous = qInstallMessageHandler(handler)
    try:
        yield
    finally:
        qInstallMessageHandler(previous)
