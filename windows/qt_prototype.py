"""Offline PySide6 layout prototype. No product profile or backend is imported."""
from pathlib import Path
import sys

from PySide6.QtCore import Qt, QSize, QRect, QRectF, QTimer, QEvent
from PySide6.QtGui import QIcon, QPixmap, QPainterPath, QPen, QColor, QPainter, QLinearGradient
from PySide6.QtWidgets import (QApplication, QCheckBox, QFrame, QHBoxLayout,
    QGridLayout, QHeaderView, QLabel, QMainWindow, QPushButton, QScrollArea,
    QSizePolicy, QStackedWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QStyledItemDelegate, QStyle, QProgressBar,
    QGraphicsDropShadowEffect, QLineEdit)
from product_version import DEVELOPMENT_VERSION


HERE = Path(__file__).resolve().parent
ROOT = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else HERE.parent
ASSETS = ROOT / 'design' / 'assets'
PRODUCT_ICON = ROOT / 'design' / 'references' / 'WoW_Forever_Logo.png'
DISCORD_IMAGE = ASSETS / 'discord' / 'discord-logo.png'
CLASSES = ('Druid', 'Hunter', 'Mage', 'Paladin', 'Priest', 'Rogue',
           'Shaman', 'Warlock', 'Warrior')
SAMPLE = (('CharacterOne', 'Azeroth', 'Druid', 32, '2 minutes ago'),
          ('CharacterTwo', 'Kalimdor', 'Warrior', 28, '5 minutes ago'),
          ('CharacterThree', 'Azeroth', 'Mage', 21, '12 minutes ago'),
          ('CharacterFour', 'Lordaeron', 'Hunter', 18, '1 hour ago'),
          ('CharacterFive', 'Kalimdor', 'Priest', 12, '3 hours ago'))


def label(text, role=None):
    widget = QLabel(text)
    if role:
        widget.setObjectName(role)
    return widget


def panel(title):
    frame = BackdropPanel() if title in ('Connection', 'WoW Installation', 'Characters') else QFrame()
    frame.setObjectName('imagePanel' if isinstance(frame, BackdropPanel) else 'panel')
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(22, 18, 22, 20)
    layout.setSpacing(12)
    layout.addWidget(label(title, 'sectionTitle'))
    return frame, layout


def icon_for(name):
    path = ASSETS / 'class' / f'{name.lower()}.png'
    return QIcon(str(path)) if path.is_file() else QIcon()


def product_icon():
    """Use the existing product logo consistently for all Qt app surfaces."""
    return QIcon(str(PRODUCT_ICON)) if PRODUCT_ICON.is_file() else QIcon()


class CharacterDelegate(QStyledItemDelegate):
    """Clip the character icon to a circle; the Class column stays square."""
    def paint(self, painter, option, index):
        if index.column() != 0 or index.data(Qt.DecorationRole) is None:
            return super().paint(painter, option, index)
        icon = index.data(Qt.DecorationRole)
        if not isinstance(icon, QIcon) or icon.isNull():
            return super().paint(painter, option, index)
        plain = index.model().data(index, Qt.DisplayRole)
        painter.save()
        selected = bool(option.state & QStyle.State_Selected)
        painter.fillRect(option.rect, option.palette.highlight() if selected else option.palette.base())
        icon_rect = QRect(option.rect.left() + 12, option.rect.center().y() - 19, 38, 38)
        clip = QPainterPath()
        clip.addEllipse(icon_rect)
        painter.setClipPath(clip)
        painter.drawPixmap(icon_rect, icon.pixmap(38, 38))
        painter.setClipping(False)
        painter.setPen(QPen(QColor('#d99528'), 2))
        painter.drawEllipse(icon_rect)
        painter.setPen(option.palette.highlightedText().color() if selected else option.palette.text().color())
        painter.drawText(option.rect.adjusted(60, 0, -4, 0), Qt.AlignVCenter, str(plain))
        painter.restore()


class ClassDelegate(QStyledItemDelegate):
    """Draw the same class PNG with a square gold border."""
    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        icon = index.data(Qt.DecorationRole)
        if isinstance(icon, QIcon) and not icon.isNull():
            painter.save()
            rect = QRect(option.rect.left() + 11, option.rect.center().y() - 19, 38, 38)
            painter.setPen(QPen(QColor('#d99528'), 2))
            painter.drawRect(rect)
            painter.restore()


class SharedArtwork:
    """One pixmap and one window-wide aspect-fill mapping for every image surface."""

    pixmap = None

    @classmethod
    def draw(cls, widget, painter, bounds):
        if cls.pixmap is None:
            cls.pixmap = QPixmap(str(ASSETS / 'header' / 'back.jpeg'))
        if cls.pixmap.isNull():
            painter.fillRect(bounds, QColor('#07131c'))
            return
        canvas = widget.window().centralWidget()
        scale = max(canvas.width() / cls.pixmap.width(), canvas.height() / cls.pixmap.height())
        origin = widget.mapTo(canvas, bounds.topLeft())
        source = QRectF(
            (cls.pixmap.width() - canvas.width() / scale) / 2 + origin.x() / scale,
            (cls.pixmap.height() - canvas.height() / scale) / 2 + origin.y() / scale,
            bounds.width() / scale,
            bounds.height() / scale,
        )
        painter.save()
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setClipRect(bounds)
        painter.drawPixmap(QRectF(bounds), cls.pixmap, source)
        painter.restore()


class BackdropPanel(QFrame):
    """Paint only this panel's clip of the shared image coordinate space."""

    def paintEvent(self, event):
        painter = QPainter(self)
        bounds = self.rect().adjusted(1, 1, -1, -1)
        SharedArtwork.draw(self, painter, bounds)
        painter.fillRect(bounds, QColor(2, 12, 19, 204))
        painter.setPen(QPen(QColor('#a36a16'), 1))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))


class Header(QFrame):
    """Draw the shared artwork with a dark text area and a gold frame."""

    def __init__(self):
        super().__init__()
        self.setObjectName('hero')
        self.setFixedHeight(190)

    def paintEvent(self, event):
        painter = QPainter(self)
        bounds = self.rect().adjusted(1, 1, -1, -1)
        SharedArtwork.draw(self, painter, bounds)
        shade = QLinearGradient(0, 0, self.width() * 0.78, 0)
        shade.setColorAt(0, QColor(2, 9, 15, 245))
        shade.setColorAt(0.55, QColor(2, 9, 15, 190))
        shade.setColorAt(1, QColor(2, 9, 15, 0))
        painter.fillRect(bounds, shade)
        painter.setPen(QPen(QColor('#a36a16'), 1))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))


class DiscordIdentity(QWidget):
    """Offline Discord mark and disabled login action for the Connection panel."""

    def __init__(self):
        super().__init__()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        mark = QLabel()
        mark.setObjectName('discordMark')
        mark.setFixedSize(94, 94)
        mark.setAlignment(Qt.AlignCenter)
        artwork = QPixmap(str(DISCORD_IMAGE))
        mark.setPixmap(artwork.scaled(86, 86, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        glow = QGraphicsDropShadowEffect(mark)
        glow.setBlurRadius(16)
        glow.setOffset(0, 0)
        glow.setColor(QColor(92, 103, 230, 125))
        mark.setGraphicsEffect(glow)
        column.addWidget(mark, alignment=Qt.AlignHCenter)
        login = QPushButton('Log in')
        login.setObjectName('discordLogin')
        login.setIcon(QIcon(artwork))
        login.setIconSize(QSize(18, 18))
        login.setFixedSize(126, 36)
        login.setEnabled(False)
        column.addWidget(login, alignment=Qt.AlignHCenter)


class InstallationStatus(QWidget):
    """Presentation-only status; no installation discovery is performed."""

    LABELS = {'found': 'Installation found', 'missing': 'Not found',
              'unselected': 'Not selected', 'unknown': 'Unknown'}

    def __init__(self, state='unselected'):
        super().__init__()
        self.setObjectName('installationStatus')
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(7)
        self.dot = QFrame()
        self.dot.setObjectName('installationDot')
        self.dot.setFixedSize(9, 9)
        self.text = label('', 'installationStateText')
        row.addWidget(self.dot)
        row.addWidget(self.text)
        self.set_state(state)

    def set_state(self, state):
        if state not in self.LABELS:
            raise ValueError('Unknown installation display state')
        self.text.setText(self.LABELS[state])
        for widget in (self.dot, self.text):
            widget.setProperty('installationState', state)
            widget.style().unpolish(widget)
            widget.style().polish(widget)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pepe's Level Tracker — prototype")
        self.resize(1536, 1024)
        self.setMinimumSize(850, 720)
        shell = QWidget()
        self.setCentralWidget(shell)
        shell_layout = QVBoxLayout(shell)
        shell_layout.setContentsMargins(8, 8, 8, 8)
        shell_layout.setSpacing(10)
        hero = Header()
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(16, 0, 16, 0)
        self._header(hero_layout)
        shell_layout.addWidget(hero)
        lower = QWidget()
        outer = QHBoxLayout(lower)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        shell_layout.addWidget(lower, 1)

        sidebar = QFrame()
        sidebar.setObjectName('sidebar')
        sidebar.setFixedWidth(250)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(18, 28, 18, 24)
        nav.setSpacing(9)
        self.pages = QStackedWidget()
        for index, name in enumerate(('Overview', 'Settings')):
            button = QPushButton(name)
            button.setObjectName('navButton')
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.select_page(i))
            nav.addWidget(button)
        nav.addStretch()
        version_info = label(
            f'Version: {DEVELOPMENT_VERSION}\nProperty of: Not you', 'muted')
        version_info.setWordWrap(True)
        version_info.setContentsMargins(0, 2, 0, 2)
        version_info.setMinimumHeight(version_info.fontMetrics().lineSpacing() * 2 + 4)
        nav.addWidget(version_info)
        outer.addWidget(sidebar)

        overview = QWidget()
        overview_layout = QVBoxLayout(overview)
        overview_layout.setContentsMargins(22, 18, 22, 22)
        overview_layout.setSpacing(22)
        self._overview(overview_layout)
        overview_layout.addStretch()
        self.pages.addWidget(overview)

        settings_page = QWidget()
        settings_layout = QVBoxLayout(settings_page)
        settings_layout.setContentsMargins(12, 10, 12, 12)
        settings_layout.setSpacing(0)
        self.settings_scroll = QScrollArea()
        self.settings_scroll.setObjectName('settingsScroll')
        self.settings_scroll.setWidgetResizable(True)
        self.settings_columns = QWidget()
        self.settings_columns.setObjectName('settingsColumns')
        self.settings_grid = QGridLayout(self.settings_columns)
        self.settings_grid.setContentsMargins(4, 4, 4, 4)
        self.settings_grid.setHorizontalSpacing(14)
        self.settings_grid.setVerticalSpacing(14)
        self._settings_minimum_card_width = 270
        self._settings_reflow_pending = False
        self._settings_column_count = None
        self.settings_cards = {}
        for index, name in enumerate(('Settings', 'Setup', 'About')):
            card, body = panel(name)
            card.setObjectName('panel')
            card.setMinimumWidth(0)
            card.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            self.settings_cards[name] = (card, body)
            self.settings_grid.addWidget(card, 0, index)
        self.settings_scroll.setWidget(self.settings_columns)
        self.settings_scroll.viewport().installEventFilter(self)
        settings_layout.addWidget(self.settings_scroll)
        self.pages.addWidget(settings_page)
        outer.addWidget(self.pages, 1)
        self.select_page(0)
        self._arrange_settings_columns()

    def _arrange_settings_columns(self):
        """Use equal columns sized for readable controls, reflowing when needed."""
        if not hasattr(self, 'settings_scroll') or not hasattr(self, 'settings_cards'):
            return
        viewport = self.settings_scroll.viewport()
        width = viewport.width()
        if width <= 0:
            return
        margins = self.settings_grid.contentsMargins()
        available = max(0, width - margins.left() - margins.right())
        spacing = self.settings_grid.horizontalSpacing()
        columns = max(1, min(3, (available + spacing) //
                             (self._settings_minimum_card_width + spacing)))
        columns = int(columns)
        cards = [self.settings_cards[name][0] for name in ('Settings', 'Setup', 'About')]
        positions = [self.settings_grid.getItemPosition(
            self.settings_grid.indexOf(card))[:2] for card in cards]
        expected = [(index // columns, index % columns) for index in range(3)]
        if self._settings_column_count == columns and positions == expected:
            return
        for card in cards:
            self.settings_grid.removeWidget(card)
        for column in range(3):
            self.settings_grid.setColumnStretch(column, 1 if column < columns else 0)
        for index, card in enumerate(cards):
            self.settings_grid.addWidget(card, index // columns, index % columns)
        self._settings_column_count = columns

    def _schedule_settings_reflow(self):
        if self._settings_reflow_pending:
            return
        self._settings_reflow_pending = True

        def reflow():
            self._settings_reflow_pending = False
            self._arrange_settings_columns()

        QTimer.singleShot(0, reflow)

    def eventFilter(self, watched, event):
        if (hasattr(self, 'settings_scroll') and
                watched is self.settings_scroll.viewport() and
                event.type() == QEvent.Resize):
            self._schedule_settings_reflow()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._arrange_settings_columns()

    def showEvent(self, event):
        super().showEvent(event)
        self._arrange_settings_columns()
        QTimer.singleShot(0, self._arrange_settings_columns)

    def _header(self, layout):
        row = QHBoxLayout()
        logo = QLabel()
        logo.setObjectName('logo')
        logo.setFixedSize(190, 175)
        logo.setAlignment(Qt.AlignCenter)
        logo_file = PRODUCT_ICON
        if logo_file.is_file():
            logo.setPixmap(QPixmap(str(logo_file)).scaled(190, 175, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        row.addWidget(logo)
        row.addSpacing(14)
        title = label("Pepe's Level Tracker", 'productTitle')
        title.setWordWrap(False)
        title.setMinimumWidth(530)
        row.addWidget(title)
        row.addStretch()
        layout.addLayout(row)

    def _overview(self, layout):
        top = QHBoxLayout()
        connection, c = panel('Connection')
        connection_content = QHBoxLayout()
        connection_content.setSpacing(12)
        identity = QVBoxLayout()
        identity.setSpacing(7)
        status = label('●  Signed in with Discord', 'status')
        status.setContentsMargins(0, 3, 0, 3)
        status.setMinimumHeight(status.fontMetrics().height() + 6)
        identity.addWidget(status)
        account = label('CharacterOne#1234', 'characterName')
        account.setContentsMargins(0, 3, 0, 3)
        account.setMinimumHeight(account.fontMetrics().height() + 6)
        identity.addWidget(account)
        identity.addWidget(label('Last sync: 2 minutes ago', 'lastSync'))
        edit = QPushButton('Edit private receiver')
        edit.setObjectName('quietButton')
        edit.setEnabled(False)
        identity.addWidget(edit, alignment=Qt.AlignLeft)
        connection_content.addLayout(identity, 1)
        connection_content.addWidget(DiscordIdentity(), alignment=Qt.AlignTop)
        c.addLayout(connection_content)
        top.addWidget(connection, 1)
        installation, w = panel('WoW Installation')
        heading = w.takeAt(0).widget()
        heading_row = QHBoxLayout()
        heading_row.addWidget(heading)
        heading_row.addStretch()
        heading_row.addWidget(InstallationStatus())
        w.insertLayout(0, heading_row)
        path_row = QHBoxLayout()
        path_row.setSpacing(10)
        path = QLineEdit('C:\\World of Warcraft (example)')
        path.setObjectName('installationPath')
        path.setReadOnly(True)
        path.setFocusPolicy(Qt.NoFocus)
        path.setToolTip('Example path only — no installation was checked')
        path_row.addWidget(path, 1)
        browse = QPushButton('Browse...')
        browse.setObjectName('installationBrowse')
        browse.setEnabled(False)
        path_row.addWidget(browse)
        w.addLayout(path_row)
        w.addWidget(label('Select your World of Warcraft installation folder.\nThe addon reads the SavedVariables file from here.', 'muted'))
        top.addWidget(installation, 1)
        layout.addLayout(top)

        characters, body = panel('Characters')
        body.addWidget(label('5 / 5 enrolled  •  example data', 'characterCount'))
        table = QTableWidget(len(SAMPLE), 5)
        table.setHorizontalHeaderLabels(('Character', 'Realm', 'Class', 'Level', 'Last Updated'))
        table.verticalHeader().hide()
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setShowGrid(False)
        table.setIconSize(QSize(38, 38))
        table.setItemDelegateForColumn(0, CharacterDelegate(table))
        table.setItemDelegateForColumn(2, ClassDelegate(table))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setMinimumHeight(340)
        for row, values in enumerate(SAMPLE):
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col in (0, 2):
                    item.setIcon(icon_for(values[2]))
                table.setItem(row, col, item)
            level_cell = QWidget()
            level_layout = QHBoxLayout(level_cell)
            level_layout.setContentsMargins(8, 0, 16, 0)
            level_layout.addWidget(label(str(values[3]), 'levelValue'))
            progress = QProgressBar()
            progress.setRange(0, 60)
            progress.setValue(values[3])
            progress.setTextVisible(False)
            progress.setFixedHeight(11)
            progress.setProperty('className', values[2])
            level_layout.addWidget(progress, 1)
            table.setCellWidget(row, 3, level_cell)
            table.setRowHeight(row, 56)
        body.addWidget(table)
        layout.addWidget(characters, 1)

        footer = QHBoxLayout()
        auto = QCheckBox('Automatic synchronization')
        auto.setChecked(True)
        auto.setEnabled(False)
        footer.addWidget(auto)
        footer.addWidget(label('Preview only — synchronization is inactive', 'muted'))
        footer.addStretch()
        sync = QPushButton('Sync now')
        sync.setObjectName('primaryButton')
        sync.setEnabled(False)
        footer.addWidget(sync)
        details = QPushButton('View details')
        details.setObjectName('primaryButton')
        details.setEnabled(False)
        footer.addWidget(details)
        layout.addLayout(footer)

    def select_page(self, index):
        self.pages.setCurrentIndex(index)
        if index == 1:
            self._schedule_settings_reflow()
        for i, button in enumerate(self.findChildren(QPushButton, 'navButton')):
            button.setChecked(i == index)


def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(product_icon())
    app.setStyle('Fusion')
    app.setStyleSheet((HERE / 'qt_prototype.qss').read_text(encoding='utf-8'))
    window = MainWindow()
    window.show()
    if '--screenshot' in sys.argv:
        target = sys.argv[sys.argv.index('--screenshot') + 1]
        def capture():
            window.grab().save(target)
            app.quit()
        QTimer.singleShot(800, capture)
    return app.exec()


if __name__ == '__main__':
    raise SystemExit(main())
