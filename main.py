"""Arena desktop entry point. All writes go through Tournament."""
import sys, sqlite3, json, csv
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QSettings, QTranslator, QLibraryInfo, QLocale, QSignalBlocker, QEvent
from PySide6.QtGui import QAction, QActionGroup, QFontDatabase, QFontMetrics, QFont, QColor, QPalette, QKeySequence, QIcon, QPainter, QPainterPath, QPixmap, QPen, QPixmapCache, QValidator
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,
 QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QLabel,QPushButton,QDialog,QDialogButtonBox,
 QLineEdit,QComboBox,QSpinBox,QAbstractSpinBox,QFileDialog,QSplitter,
 QMenu,QScrollArea,QGridLayout,QFrame,QStyleFactory,QTabWidget,QStackedWidget,QSizePolicy,QCheckBox,
 QStyledItemDelegate,QStyle,QStyleOptionViewItem)
from tournament import Tournament, ArenaError, next_free_board, _strength
from player_lists import load_players, save_players, records_from_state
from fide import search_fide
from presentation import build_view, number, duration, STATUS, PHASE, RESULT, RESULT_KEY, label, player_label, standings_rows, NameCell, name_cell, aligned_name, column_widths, combined_panel_sizes, live_rows, action_columns, fit_live_widths, fit_away_widths, step_board, step_club_strength, MAX_BOARD, player_overview, sort_standings_rows, rank_text, round_history
from i18n import tr, set_language, error_text, LANGUAGE_OPTIONS, LANGUAGE_NAMES, LOCALES
from preferences import Preferences, THEMES, PALETTES, DEFAULT_FONT_SIZE, LAYOUTS
from reports import REPORTS, build_report, build_player_reports, new_games
from printing import ReportDialog, export_pdf
from dialogs import SilentMessage
from qt_diagnostics import quiet_qt_warnings
from product import NAME, VERSION, LINUX_INSTANCE, LINUX_CLASS, DESCRIPTION, MOTTO, PROJECT_URL, SPONSORS_URL, KOFI_URL, GPL_URL
ROLE=Qt.ItemDataRole.UserRole
NAME_ROLE=int(ROLE)+1
REFRESH_MS=30_000

def strength_caption(system):
    return 'Elo-rating' if system=='elo' else 'Speelsterkte'

def arena_icon():
    # __file__ also points inside the bundle with PyInstaller.
    return QIcon(str(Path(__file__).resolve().parent / "assets" / "arena.png"))
def about_link_color(background):
    """Use a blue link with WCAG contrast against the actual window colour."""
    def luminance(c):
        def linear(x):return x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4
        return sum(w*linear(x) for w,x in zip((.2126,.7152,.0722),(c.redF(),c.greenF(),c.blueF())))
    bg=luminance(background)
    def contrast(c):
        a,b=sorted((bg,luminance(c))); return (b+.05)/(a+.05)
    choices=[QColor(c) for c in ('#205985','#a8d5ff','#000000','#ffffff')]
    return next(c for c in choices if contrast(c)>=4.5)


def sponsor_pixmap(kind, size):
    """Small vector drawings, rendered locally without emoji fonts or SVG."""
    pix=QPixmap(size*2,size*2); pix.setDevicePixelRatio(2); pix.fill(Qt.GlobalColor.transparent)
    painter=QPainter(pix); painter.setRenderHint(QPainter.RenderHint.Antialiasing); painter.scale(size/24,size/24)
    try:
        path=QPainterPath()
        if kind=='heart':
            path.moveTo(12,21); path.cubicTo(9,18,2,13,2,7.8); path.cubicTo(2,1.9,9,1,12,6)
            path.cubicTo(15,1,22,1.9,22,7.8); path.cubicTo(22,13,15,18,12,21); path.closeSubpath()
            painter.fillPath(path,QColor('#d96589'))
        else:
            pen=QPen(QColor('#b67e42'),1.8); pen.setCapStyle(Qt.PenCapStyle.RoundCap); painter.setPen(pen)
            path.moveTo(4,8); path.lineTo(17,8); path.lineTo(16,14); path.quadTo(15,18,10.5,18)
            path.quadTo(6,18,5,14); path.closeSubpath(); painter.fillPath(path,QColor('#e5b979')); painter.drawPath(path)
            handle=QPainterPath(); handle.moveTo(17,9); handle.cubicTo(24,8,23,15,16,15); painter.drawPath(handle)
            painter.drawLine(3,21,19,21); painter.drawLine(8,5,8,2); painter.drawLine(13,5,13,2)
    finally:painter.end()
    return pix


LIVE_ACTIONS=[('1–0','1-0'),('½–½','1/2-1/2'),('0–1','0-1'),('Annuleer','abort')]

class ArenaTable(QTableWidget):
    """Native Qt painting; fit contents first, then share remaining viewport width."""
    def __init__(self,headers,stretch=None,minimums=None,centred=(),compact_live=False,compact_away=False):
        super().__init__(0,len(headers))
        self.source_headers=tuple(headers); self.setHorizontalHeaderLabels([tr(h) for h in headers])
        self.stretch_columns=tuple(stretch if stretch is not None else range(len(headers)))
        self.minimums=minimums or {}
        self.centred=set(centred)
        self.compact_live=compact_live
        self.compact_away=compact_away
        self.content_widths=[]
        self.name_widths={}
        self.fit_enabled=True
        self.fit_timer=QTimer(self); self.fit_timer.setSingleShot(True)
        self.fit_timer.timeout.connect(self.fit_columns)
        self.horizontalHeader().geometriesChanged.connect(self.schedule_fit)
        self.viewport().setObjectName('arenaTableViewport')
        self.native_viewport_styled=self.viewport().testAttribute(Qt.WidgetAttribute.WA_StyledBackground)
    def apply_theme_colours(self):
        app=QApplication.instance()
        theme=getattr(app,'arena_theme','system')
        viewport=self.viewport()
        if theme=='system':rule=viewport_rule=''
        else:
            _,base,alternate,header,text,border,selection,selected=PALETTES[theme]
            rule=(f'QTableWidget {{ background-color: {base}; alternate-background-color: {alternate}; '
                  f'color: {text}; gridline-color: {border}; selection-background-color: {selection}; '
                  f'selection-color: {selected}; }} '
                  f'QHeaderView::section {{ background-color: {header}; color: {text}; '
                  f'border: 1px solid {border}; padding: 2px; }}')
            # The empty area is painted by the scroll area's child viewport,
            # not by QTableWidget itself. Give it its own scoped background.
            viewport_rule=f'QWidget#arenaTableViewport {{ background-color: {base}; }}'
        if self.styleSheet()!=rule:self.setStyleSheet(rule)
        if viewport.styleSheet()!=viewport_rule:viewport.setStyleSheet(viewport_rule)
        viewport.setBackgroundRole(QPalette.ColorRole.Base)
        viewport.ensurePolished()
        if theme=='system':
            # A stylesheet background can disable automatic filling in Qt.
            # Restore the normal QAbstractScrollArea viewport behaviour.
            viewport.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,self.native_viewport_styled)
            viewport.setAutoFillBackground(True)
        else:
            viewport.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
        viewport.update(); self.horizontalHeader().viewport().update()
    def schedule_fit(self):
        if self.fit_enabled:self.fit_timer.start(0)
    def shutdown(self):
        self.fit_enabled=False; self.fit_timer.stop()
    def measure_columns(self):
        widths=[]
        header=self.horizontalHeader()
        for col in range(self.columnCount()):
            title=self.horizontalHeaderItem(col).text()
            width=max(self.minimums.get(col,0),header.fontMetrics().horizontalAdvance(title)+30,header.minimumSectionSize())
            for row in range(self.rowCount()):
                item=self.item(row,col)
                if item is not None:
                    width=max(width,QFontMetrics(item.font()).horizontalAdvance(item.text())+24)
            widths.append(width)
        self.content_widths=widths
        self.fit_columns()
    def away_name_minimum(self):
        header=self.horizontalHeader()
        return max(75,header.minimumSectionSize(),header.fontMetrics().horizontalAdvance(self.horizontalHeaderItem(0).text())+30)
    def fit_columns(self):
        if not self.content_widths:return
        available=self.viewport().width()
        if self.compact_away:widths=fit_away_widths(self.content_widths,available,self.away_name_minimum())
        elif self.compact_live:widths=fit_live_widths(self.content_widths,available)
        else:widths=column_widths(self.content_widths,available,self.stretch_columns)
        for col,width in enumerate(widths):
            if self.columnWidth(col)!=width:self.setColumnWidth(col,width)


def marked(widget, source):
    widget.setProperty('arena_source', source)
    if isinstance(widget,QMenu):widget.setTitle(tr(source))
    else:widget.setText(tr(source))
    return widget

def button(text, fn):
    b=marked(QPushButton(),text); b.clicked.connect(fn); return b

def caption(text):return marked(QLabel(),text)

def action(text,parent,fn):
    a=marked(QAction(parent),text); a.triggered.connect(fn); return a

def row_height(t):return max(25,t.fontMetrics().height()+10)


def table(headers,stretch=None,minimums=None,centred=(),compact_live=False,compact_away=False):
    t=ArenaTable(headers,stretch,minimums,centred,compact_live,compact_away)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.verticalHeader().hide(); t.setAlternatingRowColors(True)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    t.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
    t.verticalHeader().setDefaultSectionSize(row_height(t))
    t.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    t.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    t.setMinimumHeight(75)
    t.apply_theme_colours()
    t.measure_columns()
    return t

def fill(t, rows):
    # IDs travel with each cell, not with a row index. Rebuild only on changes.
    old=t.currentItem(); key=(old.data(ROLE),old.column()) if old else None
    t.setSortingEnabled(False); t.setRowCount(len(rows)); match=None
    widths={}; fixed=QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    if t.font().pointSizeF()>0:fixed.setPointSizeF(t.font().pointSizeF())
    for row in rows:
        for j,(value,ident) in enumerate(row):
            if isinstance(value,NameCell):
                prev=widths.get(j,(0,0,0))
                widths[j]=tuple(max(a,b) for a,b in zip(prev,(len(value.name),len(f'({value.strength})'),len(value.history))))
    t.name_widths=widths
    for i,row in enumerate(rows):
        for j,(value,ident) in enumerate(row):
            item=t.item(i,j)
            if item is None:
                item=QTableWidgetItem(); t.setItem(i,j,item)
            item.setFont(fixed if isinstance(value,NameCell) else t.font())
            item.setText("  "+aligned_name(value,widths[j]) if isinstance(value,NameCell) else str(value)); item.setData(ROLE,ident if ident is not None else 0)
            item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignHCenter if j in t.centred and not isinstance(value,NameCell) else Qt.AlignmentFlag.AlignLeft))
            item.setData(NAME_ROLE,(value.name,value.strength,value.history) if isinstance(value,NameCell) else ())
            item.setToolTip((str(value)+'\n'+value.note).strip() if isinstance(value,NameCell) else '')
            item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsSelectable)
            if ident is not None and key==(ident,j): match=item
    if match is not None: t.setCurrentItem(match)
    else: t.clearSelection(); t.setCurrentCell(-1,-1)
    t.measure_columns()

def enable_standings_sorting(t, rows):
    """Keep native table items; handle header clicks without Qt virtual __lt__."""
    header=t.horizontalHeader()
    t.setSortingEnabled(False)
    header.setSectionsClickable(True)
    column, descending=0, False
    def render():
        scroll=t.verticalScrollBar().value()
        fill(t,sort_standings_rows(rows,column,descending))
        header.setSortIndicator(column,Qt.SortOrder.DescendingOrder if descending else Qt.SortOrder.AscendingOrder)
        header.setSortIndicatorShown(True)
        t.verticalScrollBar().setValue(scroll)
    def clicked(index):
        nonlocal column, descending
        descending=not descending if column==index else False
        column=index
        render()
    render()
    header.sectionClicked.connect(clicked)


def execute_table_menu(menu, position):
    """Native modal menu boundary; tests inject a choice without a Qt event loop."""
    return menu.exec(position)


def fields(title, rows, parent, *, validate=None):
    d=QDialog(parent); d.setWindowTitle(tr(title)); form=QFormLayout(d)
    for label,w in rows: form.addRow(tr(label),w)
    b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
    def accept_fields():
        if validate is not None:
            try:validate()
            except ArenaError as e:
                SilentMessage.warning(d,NAME,error_text(e)); return
        d.accept()
    b.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('Annuleer')); b.accepted.connect(accept_fields); b.rejected.connect(d.reject); form.addRow(b)
    accepted=d.exec()==QDialog.DialogCode.Accepted
    # Callers read field values after the modal closes. Keep their widgets alive.
    for _,w in rows: w.setParent(None)
    return accepted

def combo(items, current=None):
    c=QComboBox()
    for label,value in items: c.addItem(label,value)
    i=c.findData(current)
    if i>=0:c.setCurrentIndex(i)
    return c

class RatingSpinBox(QAbstractSpinBox):
    """Keep the literal input until OK; arrows never silently repair invalid text."""
    def __init__(self,system,rating=None):
        super().__init__(); self.system=system
        self.setLocale(QLocale()); self.setKeyboardTracking(False)
        self.lineEdit().setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.setValue(rating if rating is not None else (3 if system=='club' else None))

    def validate(self,text,pos):
        # Qt must not clamp or replace the typed value on focus loss.
        # Tournament's existing validation is applied on OK instead.
        return QValidator.State.Acceptable,text,pos

    def value(self):
        return _strength(self.text(),self.system)

    def setValue(self,value):
        if value is None:text=''
        elif self.system=='elo':text=str(int(value))
        else:text=self.locale().toString(float(value),'f',1)
        self.lineEdit().setText(text); self.update()

    def stepEnabled(self):
        flags=QAbstractSpinBox.StepEnabledFlag
        if not self.text().strip():return flags.StepUpEnabled
        try:value=self.value()
        except ArenaError:return flags.StepNone
        upper=4000 if self.system=='elo' else 10
        return ((flags.StepUpEnabled if value<upper else flags.StepNone)|
                (flags.StepDownEnabled if value>1 else flags.StepNone))

    def stepBy(self,steps):
        if not steps:return
        if not self.text().strip():
            if steps>0:self.setValue(min(4000 if self.system=='elo' else 10,steps))
            return
        try:value=self.value()
        except ArenaError:return
        target=(min(4000,max(1,value+steps)) if self.system=='elo'
                else step_club_strength(value,steps))
        self.setValue(target)


def rating_widget(system, rating=None):
    return RatingSpinBox(system,rating)

def status_combo(current='Ready'):
    return combo([(tr(STATUS[s]),s) for s in ('Ready','Paused','Stopped')],current)

class BoardSpinBox(QSpinBox):
    def __init__(self, value=None, occupied=()):
        super().__init__(); self.occupied=frozenset(occupied)
        self.setRange(0,MAX_BOARD); self.setSpecialValueText(tr('Vrije keuze'))
        self.setKeyboardTracking(False); self.setValue(value or 0)

    def stepBy(self, steps):
        self.setValue(step_board(self.value(),steps,self.occupied,self.maximum()))

def board_widget(value=None, occupied=()):
    return BoardSpinBox(value,occupied)

def pairing_history_text(state, a, b):
    p,q=state.member(a),state.member(b)
    n=sum(g[1]==b for g in p.games)
    lines=[tr('Eerdere ontmoetingen: {n}',n=n)]
    if n:
        lines.extend((f'{p.name}: {round_history(p,b)}',
                      f'{q.name}: {round_history(q,a)}'))
    return '\n'.join(lines)


def pairing_colour_items(state, a, b):
    w,k=state.colours(a,b)
    return [(f'{label(state.member(w))} – {label(state.member(k))}',w),
            (f'{label(state.member(k))} – {label(state.member(w))}',k)]


def pairing_info(text=''):
    info=QLabel(text); info.setTextFormat(Qt.TextFormat.PlainText)
    info.setWordWrap(True)
    info.setToolTip(tr('Terug: −1 is de laatste voltooide eigen partij. Lopende en geannuleerde partijen tellen niet mee.'))
    return info


class ManualPairingDialog(QDialog):
    """One editable form; only accepting it can commit a pairing."""
    def __init__(self,parent,state,auto_board=False):
        super().__init__(parent)
        self.setWindowTitle(tr('Handmatig paren'))
        self.state=state
        self.options=[(label(p),p.id) for p in state.players.values() if p.status=='Ready']
        self.first=combo(self.options); self.second=combo([])
        self.info=pairing_info(); self.colour=combo([])
        occupied=state.occupied_boards()
        self.board=board_widget(next_free_board(occupied) if auto_board else None,occupied=occupied)
        self.previous_first=None
        form=QFormLayout(self)
        form.addRow(tr('Speler 1'),self.first); form.addRow(tr('Speler 2'),self.second)
        form.addRow(self.info)
        form.addRow(tr('Wit – zwart'),self.colour)
        form.addRow(tr('Bord'),self.board)
        self.buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('Annuleer'))
        self.buttons.accepted.connect(self.accept); self.buttons.rejected.connect(self.reject)
        form.addRow(self.buttons)
        self.first.currentIndexChanged.connect(self.update_opponents)
        self.second.currentIndexChanged.connect(self.update_pair)
        self.update_opponents()

    def update_opponents(self):
        a=self.first.currentData(); b=self.second.currentData()
        # Preserve the selected opponent when possible; swap if the first player
        # is changed to the current opponent, rather than selecting a duplicate.
        if a==b:b=self.previous_first
        self.previous_first=a
        with QSignalBlocker(self.second):
            self.second.clear()
            for text,ident in self.options:
                if ident!=a:self.second.addItem(text,ident)
            index=self.second.findData(b)
            if index>=0:self.second.setCurrentIndex(index)
        self.update_pair()

    def update_pair(self):
        a,b=self.first.currentData(),self.second.currentData()
        self.colour.clear()
        valid=a is not None and b is not None and a!=b
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(valid)
        if not valid:self.info.clear(); return
        self.info.setText(pairing_history_text(self.state,a,b))
        for text,ident in pairing_colour_items(self.state,a,b):self.colour.addItem(text,ident)

    def accept(self):
        self.board.interpretText()
        try:
            self.state.ready_pair(self.first.currentData(),self.second.currentData())
            self.state.require_free_board(self.board.value() or None)
        except ArenaError as e:
            SilentMessage.warning(self,NAME,error_text(e)); return
        super().accept()


class FideSearchDialog(QDialog):
    """Explicit, bounded searches in the user's local FIDE text list."""
    def __init__(self,owner,path=None):
        super().__init__(owner); self.owner=owner; self.path=path; self.matches=(); self.player=None
        self.setWindowTitle(tr('FIDE-speler zoeken…')); self.resize(880,490)
        root=QVBoxLayout(self); file_row=QHBoxLayout(); root.addLayout(file_row)
        self.file_label=QLabel(); file_row.addWidget(self.file_label,1)
        file_row.addWidget(button('FIDE-lijst kiezen…',self.choose_file))
        form=QFormLayout(); root.addLayout(form)
        self.query=QLineEdit(); self.fed=QLineEdit(); self.fed.setMaxLength(3)
        form.addRow(tr('Naam of FIDE-nummer'),self.query); form.addRow(tr('Federatie (optioneel)'),self.fed)
        self.search_button=button('Zoeken',self.search); root.addWidget(self.search_button)
        self.search_button.setDefault(True)
        self.results=QTableWidget(0,7); self.results.setHorizontalHeaderLabels([tr(h) for h in ('Naam','Federatie','Elo-rating','FIDE-nummer','Titel','Geboortejaar','Flag')])
        self.results.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.results.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.results.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.results.verticalHeader().hide(); self.results.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        root.addWidget(self.results,1); self.summary=QLabel(); self.summary.setWordWrap(True); root.addWidget(self.summary)
        bar=QHBoxLayout(); root.addLayout(bar); bar.addStretch()
        self.add_button=button('Speler toevoegen',self.select_player); self.add_button.setEnabled(False); self.add_button.setAutoDefault(False)
        bar.addWidget(self.add_button); bar.addWidget(button('Annuleer',self.reject))
        self.results.itemSelectionChanged.connect(lambda:self.add_button.setEnabled(0<=self.results.currentRow()<len(self.matches) and bool(self.results.selectedItems())))
        self.results.cellDoubleClicked.connect(lambda r,c:self.select_player())
        self.update_file_label(); self.query.setFocus()
    def update_file_label(self):
        self.file_label.setText(Path(self.path).name if self.path else tr('Geen FIDE-lijst gekozen'))
        self.file_label.setToolTip(str(self.path or '')); self.search_button.setEnabled(bool(self.path))
    def choose_file(self):
        path,_=QFileDialog.getOpenFileName(self,tr('FIDE-lijst kiezen…'),str(Path.cwd()),tr('Tekstbestand (*.txt);;Alle bestanden (*)'))
        if path:
            self.path=path; self.update_file_label(); self.clear_results()
    def clear_results(self):
        self.matches=(); self.results.setRowCount(0); self.add_button.setEnabled(False); self.summary.clear()
    def search(self):
        if not self.path:return
        self.clear_results()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        error=None
        try:month,self.matches,truncated=search_fide(self.path,self.query.text(),self.fed.text())
        except (ArenaError,OSError,ValueError) as e:error=e
        finally:QApplication.restoreOverrideCursor()
        if error is not None:
            SilentMessage.warning(self,NAME,error_text(error)); return
        self.results.setRowCount(len(self.matches))
        for row,p in enumerate(self.matches):
            for col,value in enumerate((p.name,p.federation,p.rating,p.fide_id,p.title,p.birth_year,p.flag)):
                self.results.setItem(row,col,QTableWidgetItem(str(value)))
        for col in range(1,7):self.results.resizeColumnToContents(col)
        self.summary.setText(tr('Ratinglijst {month} — {n} resultaten',month=month,n=len(self.matches)) + (' — '+tr('Meer resultaten; verfijn de zoekopdracht.') if truncated else ''))
        if self.matches:self.results.selectRow(0)
    def select_player(self):
        row=self.results.currentRow()
        if 0<=row<len(self.matches) and self.results.selectedItems():
            self.player=self.matches[row]; self.accept()


class ManagePlayersDialog(QDialog):
    """One persistent editor for all players; save each player as one action."""
    def __init__(self,window,ident=None):
        super().__init__(window); self.owner=window; self.ident=None; self.original=None
        self.setWindowTitle(tr('Spelersbeheer')); self.resize(660,380)
        root=QVBoxLayout(self); content=QHBoxLayout(); root.addLayout(content,1)
        self.players=table(['Naam','Status'],stretch=(0,),centred=(1,))
        self.players.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        left=QVBoxLayout(); left.addWidget(self.players,1); content.addLayout(left,1)
        editor=QWidget(); form=QFormLayout(editor); content.addWidget(editor,1)
        self.name=QLineEdit(); self.base=QLineEdit(); self.current_status=QLabel()
        self.availability=status_combo(); self.availability_label=QLabel()
        form.addRow(tr('Naam'),self.name); form.addRow(tr(strength_caption(self.owner.t.state().rating_system)),self.base)
        form.addRow(tr('Huidige status'),self.current_status)
        form.addRow(self.availability_label,self.availability)
        self.save_button=button('Opslaan',self.save_current); self.save_button.setDefault(True); form.addRow(self.save_button)
        self.help=QLabel(tr('Selecteer een speler, wijzig de gegevens en kies Opslaan. Het venster blijft open.')); self.help.setWordWrap(True); form.addRow(self.help)
        self.add_button=button('Speler toevoegen',self.add_player); self.add_button.setAutoDefault(False); form.addRow(self.add_button)
        close=button('Sluiten',self.reject); close.setAutoDefault(False); root.addWidget(close)
        self.players.currentCellChanged.connect(self.selection_changed)
        self.name.textChanged.connect(self.update_dirty); self.base.textChanged.connect(self.update_dirty); self.availability.currentIndexChanged.connect(self.update_dirty)
        self.reload_players()
        if ident is not None and ident in self.owner.t.state().players:
            self.load_player(ident); self.reload_players()
        elif self.players.rowCount():self.players.setCurrentCell(0,0)
        else:self.update_dirty()

    def values(self):return (self.name.text(),self.base.text(),self.availability.currentData())
    def dirty(self):return self.ident is not None and self.original!=self.values()
    def update_dirty(self,*args):
        selected=self.ident is not None
        for widget in (self.name,self.base,self.availability):widget.setEnabled(selected)
        self.save_button.setEnabled(self.dirty())
        self.help.setText(tr('Selecteer een speler, wijzig de gegevens en kies Opslaan. Het venster blijft open.' if selected else 'Nog geen spelers. Kies Speler toevoegen om te beginnen.'))

    def add_player(self):
        if not self.resolve_dirty():return
        before=set(self.owner.t.state().players)
        if not self.owner.add_player(self):return
        added=set(self.owner.t.state().players)-before
        if not added:return
        self.ident=next(iter(added)); self.reload_players(); self.load_player(self.ident)

    def reload_players(self):
        s=self.owner.t.state()
        rows=[[(name_cell(p),p.id),(tr(STATUS[p.status]),p.id)] for p in s.players.values()]
        with QSignalBlocker(self.players):
            fill(self.players,rows)
            if self.ident is not None:
                for row in range(self.players.rowCount()):
                    if self.players.item(row,0).data(ROLE)==self.ident:
                        self.players.setCurrentCell(row,0); break

    def load_player(self,ident):
        p=self.owner.t.state().member(ident); self.ident=ident
        self.name.setText(p.name); self.base.setText(number(p.base)); self.current_status.setText(tr(STATUS[p.status]))
        self.availability_label.setText(tr('Na partij' if p.status=='Playing' else 'Beschikbaarheid'))
        self.availability.setCurrentIndex(self.availability.findData(p.after_game if p.status=='Playing' else p.status))
        self.original=self.values(); self.update_dirty()

    def save_current(self):
        if not self.dirty():return True
        n,b,st=self.values(); ident=self.ident
        if not self.owner.run(lambda:self.owner.t.update_player(ident,name=n,base=b,status=st)):return False
        self.reload_players(); self.load_player(ident); return True

    def resolve_dirty(self):
        if not self.dirty():return True
        box=SilentMessage(self,tr('Niet-opgeslagen wijzigingen'),tr('Wijzigingen aan {name} opslaan?',name=self.original[0]))
        save=box.add_choice(tr('Opslaan'),QDialogButtonBox.ButtonRole.AcceptRole,'save')
        box.add_choice(tr('Niet opslaan'),QDialogButtonBox.ButtonRole.DestructiveRole,'discard')
        box.add_choice(tr('Annuleer'),QDialogButtonBox.ButtonRole.RejectRole,'cancel')
        try: chosen=box.ask(save,'cancel')
        finally: box.deleteLater()
        if chosen=='save':return self.save_current()
        return chosen=='discard'

    def selection_changed(self,row,col,*args):
        item=self.players.item(row,0)
        if item is None:return
        ident=item.data(ROLE)
        if ident==self.ident:return
        if not self.resolve_dirty():
            self.reload_players(); return
        self.load_player(ident)
        # Saving the previous player may have restored its selected row.
        with QSignalBlocker(self.players):
            for r in range(self.players.rowCount()):
                if self.players.item(r,0).data(ROLE)==ident:self.players.setCurrentCell(r,0); break

    def reject(self):
        if self.resolve_dirty():super().reject()


class PlayerPrintDelegate(QStyledItemDelegate):
    """Keep native item check states and painting, centring just the indicator."""
    def initStyleOption(self,option,index):
        super().initStyleOption(option,index)
        if index.column()==1 and option.text:
            # Visual inset only; the model retains the original player name.
            option.text='  '+option.text

    def check_option(self,option,index):
        opt=QStyleOptionViewItem(option); self.initStyleOption(opt,index)
        style=opt.widget.style() if opt.widget else QApplication.style()
        rect=style.subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator,opt,opt.widget)
        rect.moveCenter(opt.rect.center())
        return opt,style,rect

    def paint(self,painter,option,index):
        if index.column()!=0:
            super().paint(painter,option,index); return
        opt,style,rect=self.check_option(option,index)
        # Paint the complete normal cell first, without its left-hand indicator.
        opt.features &= ~QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem,opt,painter,opt.widget)
        opt.rect=rect
        opt.state &= ~(QStyle.StateFlag.State_HasFocus|QStyle.StateFlag.State_On|QStyle.StateFlag.State_Off|QStyle.StateFlag.State_NoChange)
        opt.state |= {Qt.CheckState.Checked:QStyle.StateFlag.State_On,
                      Qt.CheckState.Unchecked:QStyle.StateFlag.State_Off,
                      Qt.CheckState.PartiallyChecked:QStyle.StateFlag.State_NoChange}[opt.checkState]
        style.drawPrimitive(QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck,opt,painter,opt.widget)

    def editorEvent(self,event,model,option,index):
        if index.column()!=0 or event.type() not in (QEvent.Type.MouseButtonPress,QEvent.Type.MouseButtonRelease,QEvent.Type.MouseButtonDblClick):
            return super().editorEvent(event,model,option,index)
        flags=index.flags()
        if not (flags & Qt.ItemFlag.ItemIsEnabled and flags & Qt.ItemFlag.ItemIsUserCheckable):return False
        opt,style,rect=self.check_option(option,index)
        if event.button()!=Qt.MouseButton.LeftButton or not rect.contains(event.position().toPoint()):return False
        if event.type()!=QEvent.Type.MouseButtonRelease:return True
        state=Qt.CheckState.Unchecked if opt.checkState==Qt.CheckState.Checked else Qt.CheckState.Checked
        return model.setData(index,state.value,Qt.ItemDataRole.CheckStateRole)


class PlayerPrintSelectionDialog(QDialog):
    """Select any number of participants, including unplayed players."""
    def __init__(self,parent,players,rating_system):
        super().__init__(parent); self.setWindowTitle(tr('Spelersoverzichten afdrukken')); self.resize(620,520)
        self.records=sorted(players,key=lambda p:(p.name.casefold(),p.id))
        root=QVBoxLayout(self)
        explanation=QLabel(tr('Selecteer de spelers van wie je een overzicht wilt afdrukken.')); explanation.setWordWrap(True); root.addWidget(explanation)
        self.search=QLineEdit(); self.search.setPlaceholderText(tr('Zoek op naam…')); root.addWidget(self.search)
        bar=QHBoxLayout(); root.addLayout(bar)
        bar.addWidget(button('Alles selecteren',lambda:self.select_all(True))); bar.addWidget(button('Niets selecteren',lambda:self.select_all(False))); bar.addStretch()
        self.players=QTableWidget(len(self.records),3); self.players.setHorizontalHeaderLabels([tr('Selectie'),tr('Naam'),tr('Elo-rating' if rating_system=='elo' else 'Speelsterkte')]); self.players.verticalHeader().hide()
        self.players.setItemDelegate(PlayerPrintDelegate(self.players))
        self.players.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.players.setAlternatingRowColors(True)
        self.players.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        self.players.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.players.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.ResizeToContents)
        for i,p in enumerate(self.records):
            check=QTableWidgetItem(); check.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable); check.setCheckState(Qt.CheckState.Unchecked); check.setData(ROLE,p.id); self.players.setItem(i,0,check)
            for col,value in ((1,p.name),(2,number(p.base))):
                item=QTableWidgetItem(value); item.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsSelectable)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignLeft if col==1 else Qt.AlignmentFlag.AlignHCenter))
                self.players.setItem(i,col,item)
        root.addWidget(self.players,1)
        self.count=QLabel(); root.addWidget(self.count)
        bar=QHBoxLayout(); root.addLayout(bar)
        self.preview_button=button('Afdrukvoorbeeld',self.accept); self.preview_button.setDefault(True)
        bar.addWidget(self.preview_button,1); bar.addWidget(button('Annuleer',self.reject))
        self.search.textChanged.connect(self.filter_rows); self.players.itemChanged.connect(self.update_count)
        self.update_count(); self.search.setFocus()

    def filter_rows(self,text):
        for i,p in enumerate(self.records):self.players.setRowHidden(i,text.casefold() not in p.name.casefold())

    def select_all(self,checked):
        with QSignalBlocker(self.players):
            for i in range(len(self.records)):self.players.item(i,0).setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self.update_count()

    def selected_ids(self):
        return tuple(p.id for i,p in enumerate(self.records) if self.players.item(i,0).checkState()==Qt.CheckState.Checked)

    def update_count(self,*args):
        n=len(self.selected_ids()); self.count.setText(tr('{n} van {total} spelers geselecteerd',n=n,total=len(self.records)))
        self.preview_button.setText(tr('Afdrukvoorbeeld')+f' ({n})'); self.preview_button.setEnabled(n>0)

    def accept(self):
        if self.selected_ids():super().accept()


class PlayerOverviewDialog(QDialog):
    def __init__(self,window,overview,rating_system):
        super().__init__(window); self.setWindowTitle(tr('Spelersoverzicht')); self.resize(660,400)
        root=QVBoxLayout(self); summary=QHBoxLayout(); root.addLayout(summary)
        self.summary_left=QFormLayout(); self.summary_right=QFormLayout()
        summary.addLayout(self.summary_left,1); summary.addLayout(self.summary_right,1)
        for form,entries in ((self.summary_left,[('Naam',overview.name),
                            (strength_caption(rating_system),overview.base),('Huidige status',overview.status)]),
                            (self.summary_right,[('Plaats',rank_text(overview.rank)),
                            ('Gespeeld',overview.score),('W / R / V',overview.results)])):
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)
            for title,value in entries:
                value_label=QLabel(); value_label.setTextFormat(Qt.TextFormat.PlainText); value_label.setText(value)
                value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                form.addRow(tr(title),value_label)
        self.games=table(['Nr','Tegenstander','Kleur','Punten','Terug'],stretch=(1,),centred=(0,2,3,4))
        fill(self.games,[[(v,None) for v in (*row,f'-{offset}')] for offset,row in enumerate(overview.games,1)]); root.addWidget(self.games,1)
        self.games.horizontalHeaderItem(4).setToolTip(tr('Terug: −1 is de laatste voltooide eigen partij. Lopende en geannuleerde partijen tellen niet mee.'))
        buttons=QHBoxLayout(); root.addLayout(buttons)
        self.edit_requested=False
        self.print_button=button('Afdrukken…',lambda:window.print_kind('player',self,ident=self.player_id)); buttons.addWidget(self.print_button); self.print_button.setEnabled(False)
        self.edit_button=button('Spelersbeheer',self.edit); buttons.addWidget(self.edit_button)
        close=button('Sluiten',self.reject); close.setDefault(True); buttons.addWidget(close)

    def edit(self):
        self.edit_requested=True; self.accept()


class ImportStatusCombo(QComboBox):
    def wheelEvent(self,event):
        # Scrolling the roster must not accidentally change availability.
        event.ignore()

class ImportPlayersDialog(QDialog):
    """Select present members and fill missing ratings without changing the source."""
    def __init__(self,parent,records,state):
        super().__init__(parent); self.setWindowTitle(tr('Spelers laden…')); self.resize(690,520)
        self.system=state.rating_system; self.records=records; self.existing={p.name.casefold() for p in state.players.values()}; self.status_choices={}
        layout=QVBoxLayout(self); layout.addWidget(QLabel(tr('Selecteer aanwezige spelers. Vul ontbrekende sterktes aan. Bestaande spelers worden niet gewijzigd.')))
        self.search=QLineEdit(); self.search.setPlaceholderText(tr('Zoek op naam…')); layout.addWidget(self.search)
        row=QHBoxLayout(); layout.addLayout(row)
        row.addWidget(button('Alles selecteren',lambda:self.select_visible(True))); row.addWidget(button('Niets selecteren',lambda:self.select_visible(False))); row.addStretch()
        self.players=QTableWidget(len(records),4); self.players.setHorizontalHeaderLabels([tr('Selectie'),tr('Naam'),tr(strength_caption(self.system)),tr('Status')]); self.players.verticalHeader().hide()
        self.players.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        for col in (0,2):self.players.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeMode.ResizeToContents)
        self.players.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeMode.Interactive)
        layout.addWidget(self.players,1)
        for i,p in enumerate(records):
            duplicate=p.name.casefold() in self.existing
            check=QTableWidgetItem(); check.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable if not duplicate else Qt.ItemFlag.NoItemFlags); check.setCheckState(Qt.CheckState.Unchecked)
            self.players.setItem(i,0,check)
            name=QTableWidgetItem(p.name); name.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsSelectable); self.players.setItem(i,1,name)
            rating=QTableWidgetItem(p.rating(self.system)); rating.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsSelectable|(Qt.ItemFlag.ItemIsEditable if not duplicate else Qt.ItemFlag.NoItemFlags)); self.players.setItem(i,2,rating)
            if duplicate:
                status=QTableWidgetItem(tr('Reeds aanwezig')); status.setFlags(Qt.ItemFlag.ItemIsEnabled); self.players.setItem(i,3,status)
            else:
                status=ImportStatusCombo()
                for key in ('Ready','Paused','Stopped'):status.addItem(tr(STATUS[key]),key)
                status.setCurrentIndex(0); self.status_choices[i]=status
                self.players.setCellWidget(i,3,status)
        status_width=max([self.players.fontMetrics().horizontalAdvance(tr('Reeds aanwezig'))+20,
                          self.players.fontMetrics().horizontalAdvance(tr('Status'))+20]+[c.sizeHint().width()+12 for c in self.status_choices.values()])
        self.players.setColumnWidth(3,status_width)
        self.players.verticalHeader().setDefaultSectionSize(max([row_height(self.players)]+[c.sizeHint().height()+4 for c in self.status_choices.values()]))
        self.search.textChanged.connect(self.filter_rows)
        self.count=QLabel(); layout.addWidget(self.count)
        buttons=QDialogButtonBox(); self.add_button=buttons.addButton(tr('Spelers toevoegen'),QDialogButtonBox.ButtonRole.AcceptRole); cancel=buttons.addButton(tr('Annuleer'),QDialogButtonBox.ButtonRole.RejectRole)
        self.add_button.clicked.connect(self.validate_selection); cancel.clicked.connect(self.reject); layout.addWidget(buttons)
        self.players.itemChanged.connect(self.update_count); self.update_count()
    def filter_rows(self,text):
        for i,p in enumerate(self.records):self.players.setRowHidden(i,text.casefold() not in p.name.casefold())
    def select_visible(self,checked):
        with QSignalBlocker(self.players):
            for i,p in enumerate(self.records):
                if not self.players.isRowHidden(i) and p.name.casefold() not in self.existing:self.players.item(i,0).setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self.update_count()
    def selected_players(self):
        return [(p.name,self.players.item(i,2).text(),self.status_choices[i].currentData()) for i,p in enumerate(self.records) if p.name.casefold() not in self.existing and self.players.item(i,0).checkState()==Qt.CheckState.Checked]
    def update_count(self,*args):
        count=len(self.selected_players()); self.count.setText(tr('{n} spelers geselecteerd',n=count)); self.add_button.setEnabled(count>0)
    def validate_selection(self):
        from tournament import _strength
        for name,value,status in self.selected_players():
            try:_strength(value,self.system)
            except ArenaError as e:
                SilentMessage.warning(self,NAME,f'{name}: {error_text(e)}'); return
        self.accept()

class ReadyHeading(QWidget):
    """Use a single line when both texts fit; otherwise wrap onto separate lines."""
    def __init__(self,title,counts):
        super().__init__(); self.title=title; self.counts=counts; self.inline=None
        self.grid=QGridLayout(self); self.grid.setContentsMargins(0,0,0,0)
        self.grid.setHorizontalSpacing(12); self.grid.setVerticalSpacing(3)
        for label in (title,counts):
            label.setWordWrap(True)
            label.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        title.setAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        counts.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        self.reflow()
    def reflow(self):
        visible=not self.counts.isHidden()
        need=(self.title.fontMetrics().horizontalAdvance(self.title.text())+
              self.counts.fontMetrics().horizontalAdvance(self.counts.text())+self.grid.horizontalSpacing()+4)
        inline=not visible or self.width()>=need
        if inline==self.inline:return
        self.inline=inline
        for label in (self.title,self.counts):self.grid.removeWidget(label)
        self.grid.setColumnStretch(0,1); self.grid.setColumnStretch(1,0)
        self.grid.setColumnMinimumWidth(1,0)
        self.counts.setAlignment((Qt.AlignmentFlag.AlignRight if inline else Qt.AlignmentFlag.AlignLeft)|Qt.AlignmentFlag.AlignVCenter)
        if inline and visible:
            # Natural width for the counter block; title uses the remaining width.
            self.grid.addWidget(self.title,0,0); self.grid.addWidget(self.counts,0,1)
            self.grid.setColumnMinimumWidth(1,self.counts.fontMetrics().horizontalAdvance(self.counts.text())+2)
        else:
            self.grid.addWidget(self.title,0,0,1,2); self.grid.addWidget(self.counts,1,0,1,2)
        self.updateGeometry()
    def refresh(self):
        # Recompute after changing language, font or the number of digits.
        self.inline=None; self.reflow()
    def resizeEvent(self,event):
        super().resizeEvent(event); self.reflow()

class LiveWindow(QWidget):
    """An owned top-level window; closing it rejoins the main window."""
    def __init__(self,owner):
        super().__init__(owner,Qt.WindowType.Window); self.owner=owner
        self.setWindowIcon(arena_icon()); self.resize(850,580)
        QVBoxLayout(self)
    def closeEvent(self,event):
        if not self.owner.closing and self.owner.layout_mode=='separate':
            self.owner.choose_layout('combined')
        event.accept()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        owner=getattr(self,'owner',None)
        if owner is not None and owner.layout_mode=='separate' and not owner.closing:owner.layout_timer.start(0)

class Window(QMainWindow):
    def __init__(self,settings=None):
        super().__init__(); self.settings=settings; self.prefs=Preferences.load(settings); self.first_preferences=not Preferences.has_saved(settings)
        app=QApplication.instance()
        if not hasattr(app,'arena_native_font'):
            app.arena_native_font=QFont(app.font()); app.arena_native_palette=QPalette(app.palette()); app.arena_native_style=app.style().objectName()
        self.apply_appearance()
        self.t=None; self.last=None; self.fide_path=None; self.latest_pair_ids=(); self.warned=None; self.layout_mode='combined'; self.closing=False; self.saved_split_sizes=None; self.resize(1100,720)
        self.setWindowTitle(f'{NAME} v{VERSION} — {tr("Geen toernooi geopend")}'); self.setWindowIcon(arena_icon()); self.setMinimumSize(760,480)
        central=QWidget(); self.setCentralWidget(central); root=QVBoxLayout(central)
        # Keep the first-start language selector in the menu bar itself.
        self.menuBar().setNativeMenuBar(False)
        self.quick_language=combo(LANGUAGE_OPTIONS,self.prefs.language)
        self.quick_language.setToolTip('Nederlands / English / Français / Deutsch / Español')
        self.menuBar().setCornerWidget(self.quick_language,Qt.Corner.TopRightCorner)
        self.quick_language.setVisible(self.first_preferences)
        self.quick_language.activated.connect(self.select_initial_language)
        self.counts=QLabel(''); self.counts.hide()
        self.layout_stack=QStackedWidget(); root.addWidget(self.layout_stack,1)
        self.tabs=QTabWidget(); self.separate_ready=QWidget(); QVBoxLayout(self.separate_ready).setContentsMargins(0,0,0,0)
        split=QSplitter(Qt.Orientation.Vertical); self.split=split; self.manual_layout=False; self.setting_split=False; split.setChildrenCollapsible(False); split.setHandleWidth(11); self.layout_stack.addWidget(split)
        self.layout_stack.addWidget(self.tabs); self.layout_stack.addWidget(self.separate_ready)
        self.split_top=QWidget(); self.split_bottom=QWidget()
        for host in (self.split_top,self.split_bottom):
            QVBoxLayout(host).setContentsMargins(0,0,0,0); split.addWidget(host)
        self.layout_timer=QTimer(self); self.layout_timer.setSingleShot(True); self.layout_timer.timeout.connect(self.auto_layout)
        split.splitterMoved.connect(self.split_moved)
        top=QWidget(); self.top_panel=top; l=QVBoxLayout(top); l.setContentsMargins(0,0,0,3); self.ready_caption=caption('Ready — langst wachtende eerst. Klik op een kandidaat om te paren.'); self.ready_heading=ReadyHeading(self.ready_caption,self.counts); l.addWidget(self.ready_heading)
        self.ready=table(['Naam','Laatste 2','Optie 1','Optie 2','Optie 3','Optie 4'],stretch=(0,2,3,4,5),centred=(1,)); self.ready.setMinimumHeight(29); l.addWidget(self.ready,1)
        actions=QHBoxLayout(); self.ready_actions=actions; l.addLayout(actions); self.column_buttons=[]
        for col in range(4):
            b=QPushButton(tr('Optie {n} paren',n=col+1)); b.clicked.connect(lambda checked=False,c=col:self.pair_column(c)); b.setEnabled(False); actions.addWidget(b); self.column_buttons.append(b)
        self.ready.cellClicked.connect(self.ready_click); self.ready.cellDoubleClicked.connect(self.ready_double_click)
        self.ready.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu); self.ready.customContextMenuRequested.connect(self.ready_option_menu)
        self.ready_name_timer=QTimer(self); self.ready_name_timer.setSingleShot(True); self.ready_name_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.ready_name_timer.timeout.connect(self.open_pending_ready_name); self.pending_ready_name=None
        self.split_top.layout().addWidget(top)
        bottom=QWidget(); self.bottom_panel=bottom; bl=QHBoxLayout(bottom); bl.setContentsMargins(0,8,0,0); bl.setSpacing(12); self.split_bottom.layout().addWidget(bottom)
        live=QWidget(); self.live_panel=live; ll=QVBoxLayout(live); ll.setContentsMargins(0,0,0,0); self.live_caption=caption('Lopende partijen — klik op Plays voor de uitslag'); ll.addWidget(self.live_caption)
        self.live=table(['Wit','Zwart','Bord','Start','Resultaat'],stretch=(0,1),minimums={0:110,1:110,4:94},centred=(2,3,4),compact_live=True); self.live.setMinimumHeight(48); self.live.verticalHeader().setDefaultSectionSize(row_height(self.live)); ll.addWidget(self.live,1)
        self.live.cellClicked.connect(self.live_click)
        self.live.cellDoubleClicked.connect(self.live_double_click)
        live.setMinimumWidth(365); bl.addWidget(live,3)
        self.result_menu=QMenu(self.live)
        for text,value in LIVE_ACTIONS:
            a=marked(QAction(self.result_menu),text); a.setData(value); self.result_menu.addAction(a)
        # The action panel has a fixed width; live and away share remaining width.
        self.tools=QScrollArea(); self.tools.setWidgetResizable(True); self.tools.setFrameShape(QFrame.Shape.NoFrame); self.tools.setMinimumHeight(0)
        self.tools.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tools.viewport().setObjectName('arenaToolsViewport')
        self.tools_widget=QWidget(); self.tools_widget.setObjectName('arenaToolsContents'); self.tools_grid=QGridLayout(self.tools_widget); self.tools_grid.setContentsMargins(0,0,0,0); self.tools_grid.setSpacing(5); self.tools_grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.action_buttons={}; self.tool_columns=0
        for text,fn in [('Uitslag',self.finish),('Kleuren wisselen',self.swap),('＋ Speler',self.add),('Spelersbeheer',self.manage),('Manueel paren',self.manual),('Klassement',self.standings),('Partijhistoriek',self.history),('Logboek',self.log)]:
            b=button(text,fn); self.action_buttons[text]=b
        self.tools.setWidget(self.tools_widget); self.set_tools_columns(2)
        self.tools_panel=QWidget(); self.tools_panel.setObjectName('arenaToolsPanel'); self.tools_layout=QVBoxLayout(self.tools_panel); self.tools_layout.setSpacing(0)
        self.tools_layout.addWidget(self.tools,1); self.align_tools()
        bl.addWidget(self.tools_panel); self.match_tools_background()
        away=QWidget(); self.away_panel=away; away.hide(); al=QVBoxLayout(away); al.setContentsMargins(0,0,0,0); al.addWidget(caption('Pauze / gestopt')); self.away=table(['Speler','Status'],stretch=(0,),centred=(1,),compact_away=True); self.away.setMinimumHeight(35); al.addWidget(self.away); away.setMinimumWidth(180); bl.addWidget(away,1)
        self.away.cellClicked.connect(self.away_click); self.away.cellDoubleClicked.connect(self.away_double_click)
        self.away_status_menu=QMenu(self.away)
        self.away_status_actions={}
        group=QActionGroup(self.away_status_menu); group.setExclusive(True)
        for status in ('Ready','Paused','Stopped'):
            a=marked(QAction(self.away_status_menu),STATUS[status]); a.setData(status); a.setCheckable(True)
            group.addAction(a); self.away_status_menu.addAction(a); self.away_status_actions[status]=a
        split.setStretchFactor(0,1); split.setStretchFactor(1,1)
        self.split_tip='Sleep om de ruimte tussen Ready en Lopende partijen te verdelen. Beeld → Automatische ruimteverdeling herstelt de automatische verdeling.'; split.handle(1).setToolTip(tr(self.split_tip))
        self.match_splitter_background()
        self.file_menu=marked(QMenu(self),'Bestand'); self.menuBar().addMenu(self.file_menu)
        for text,fn in [('Nieuw toernooi',self.new),('Openen / hervatten',self.open),('Toernooi hernoemen…',self.rename_tournament),('Back-up maken',self.backup),('Herstellen uit back-up',self.restore),('Afsluiten',self.close)]:
            a=action(text,self,fn); self.file_menu.addAction(a)
            if text=='Nieuw toernooi':self.new_action=a; a.setShortcut('Ctrl+N')
            if text=='Openen / hervatten':self.open_action=a; a.setShortcut('Ctrl+O')
            if text=='Toernooi hernoemen…':self.rename_action=a
            if text=='Back-up maken':self.backup_action=a
            if text=='Afsluiten':self.quit_action=a; a.setShortcut('Ctrl+Q')
        self.print_menu=marked(QMenu(self),'Afdrukken'); self.file_menu.insertMenu(self.backup_action,self.print_menu)
        self.print_actions={}
        for kind,title in REPORTS:
            a=action('Spelersoverzichten…' if kind=='player' else title,self,lambda checked=False,k=kind:self.print_kind(k)); self.print_menu.addAction(a); self.print_actions[kind]=a
        self.view_menu=marked(QMenu(self),'Beeld'); self.menuBar().addMenu(self.view_menu)
        self.auto_layout_action=action('Automatische ruimteverdeling',self,self.reset_layout); self.view_menu.addAction(self.auto_layout_action)
        self.layout_menu=marked(QMenu(self),'Schermindeling'); self.view_menu.addMenu(self.layout_menu)
        self.layout_group=QActionGroup(self); self.layout_group.setExclusive(True); self.layout_actions={}
        for mode,text in LAYOUTS.items():
            a=action(text,self,lambda checked=False,m=mode:self.choose_layout(m)); a.setCheckable(True)
            self.layout_group.addAction(a); self.layout_menu.addAction(a); self.layout_actions[mode]=a
        self.layout_actions['combined'].setChecked(True)
        self.view_menu.addSeparator()
        a=action('Lettergrootte vergroten',self,lambda:self.change_font(1)); a.setShortcuts([QKeySequence('Ctrl++'),QKeySequence('Ctrl+=')]); self.view_menu.addAction(a)
        a=action('Lettergrootte verkleinen',self,lambda:self.change_font(-1)); a.setShortcut('Ctrl+-'); self.view_menu.addAction(a)
        a=action('Standaardlettergrootte',self,lambda:self.update_preferences(replace(self.prefs,font_size=DEFAULT_FONT_SIZE))); a.setShortcut('Ctrl+0'); self.view_menu.addAction(a)
        self.view_menu.addSeparator(); self.view_menu.addAction(action('Instellingen',self,self.preferences_dialog))
        self.actions_menu=marked(QMenu(self),'Acties'); self.menuBar().addMenu(self.actions_menu)
        self.import_action=action('Spelers laden…',self,self.import_players); self.actions_menu.addAction(self.import_action)
        self.export_action=action('Spelerslijst opslaan…',self,self.export_players); self.actions_menu.addAction(self.export_action)
        self.fide_action=action('FIDE-speler zoeken…',self,self.find_fide_player); self.actions_menu.addAction(self.fide_action)
        self.extra_separator=self.actions_menu.addSeparator(); self.extra_actions=[]
        for text,fn in [('Speler toevoegen',self.add),('Spelersbeheer',self.manage),('Manueel paren',self.manual),('Klassement',self.standings),('Partijhistoriek',self.history),('Logboek',self.log)]:
            a=action(text,self,fn); a.setVisible(False); self.actions_menu.addAction(a); self.extra_actions.append(a)
        self.extra_separator.setVisible(False)
        self.actions_menu.addSeparator()
        self.phase_action=action('Toernooifase',self,self.phase); self.actions_menu.addAction(self.phase_action)
        self.help_menu=marked(QMenu(self),'Help'); self.menuBar().addMenu(self.help_menu)
        self.about_action=action('Over',self,self.about); self.help_menu.addAction(self.about_action)
        self.update_action_availability()
        self.statusBar().hide()
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(REFRESH_MS)
        # QMainWindow already existed when the application font changed, and
        # some native styles supply class-specific fonts to newly made widgets.
        self.sync_widget_fonts()
        for t in (self.ready,self.live,self.away):
            t.verticalHeader().setDefaultSectionSize(row_height(t)); t.measure_columns()
        self.set_tools_columns(self.tool_columns,force=True); self.align_tools()
        self.live_window=LiveWindow(self)
        for a in (self.new_action,self.open_action,self.quit_action):self.live_window.addAction(a)
        self.tabs.currentChanged.connect(self.tab_changed)
        self.set_layout_mode(self.prefs.layout)
        self.match_pair_buttons()
        self.layout_timer.start(0)
    def tab_changed(self,index):
        if self.layout_mode=='tabs':self.layout_timer.start(0)
    def choose_layout(self,mode):
        if mode not in LAYOUTS:return
        # A layout choice is a personal preference, not a tournament edit.
        self.prefs=replace(self.prefs,layout=mode); self.prefs.save(self.settings)
        self.first_preferences=False; self.quick_language.hide()
        self.set_layout_mode(mode)
    def update_layout_labels(self):
        if self.tabs.count()==2:
            self.tabs.setTabText(0,tr('Ready')+(f' ({len(self.last.ready)})' if self.last else ''))
            self.tabs.setTabText(1,tr('Lopende partijen')+(f' ({len(self.last.live)})' if self.last else ''))
        title=f'{NAME} v{VERSION} — {tr("Lopende partijen")}'
        if self.last:title+=f' — {self.last.name}'
        self.live_window.setWindowTitle(title)
    def set_layout_mode(self,mode):
        if mode not in LAYOUTS:mode='combined'
        self.layout_actions[mode].setChecked(True)
        if mode!=self.layout_mode:
            self.clear_ready_name(); self.layout_timer.stop(); self.result_menu.close(); self.away_status_menu.close()
            if self.layout_mode=='combined':self.saved_split_sizes=self.split.sizes()
            self.layout_mode=mode
            self.live_window.hide()
            while self.tabs.count():self.tabs.removeTab(0)
            for host in (self.split_top,self.split_bottom,self.separate_ready,self.live_window):
                for panel in (self.top_panel,self.bottom_panel):host.layout().removeWidget(panel)
            if mode=='combined':
                self.split_top.layout().addWidget(self.top_panel); self.split_bottom.layout().addWidget(self.bottom_panel)
                self.layout_stack.setCurrentWidget(self.split)
                self.top_panel.show(); self.bottom_panel.show()
                if self.manual_layout and self.saved_split_sizes:
                    self.setting_split=True
                    try:self.split.setSizes(self.saved_split_sizes)
                    finally:self.setting_split=False
            elif mode=='tabs':
                self.tabs.addTab(self.top_panel,tr('Ready')); self.tabs.addTab(self.bottom_panel,tr('Lopende partijen'))
                self.layout_stack.setCurrentWidget(self.tabs); self.tabs.setCurrentIndex(0)
                self.top_panel.show()
            else:
                self.separate_ready.layout().addWidget(self.top_panel); self.live_window.layout().addWidget(self.bottom_panel)
                self.layout_stack.setCurrentWidget(self.separate_ready)
                self.top_panel.show(); self.bottom_panel.show()
                if self.isVisible():self.live_window.show()
            # Reparenting changes the style context; refresh explicit theme roles.
            self.sync_widget_palettes(); self.sync_widget_fonts(); self.match_tools_background()
        self.auto_layout_action.setEnabled(mode=='combined')
        self.extra_separator.setVisible(mode!='combined')
        for a in self.extra_actions:a.setVisible(mode!='combined')
        self.update_layout_labels(); self.ready_heading.refresh(); self.layout_timer.start(0)
    def showEvent(self,event):
        super().showEvent(event)
        if getattr(self,'layout_mode',None)=='separate' and not self.closing:self.live_window.show()
    def apply_appearance(self):
        app=QApplication.instance(); set_language(self.prefs.language)
        if getattr(app,'arena_language',None)!=self.prefs.language:
            old=getattr(app,'arena_translator',None)
            if old is not None:app.removeTranslator(old); old.deleteLater()
            app.arena_translator=None
            QLocale.setDefault(QLocale(LOCALES[self.prefs.language]))
            if self.prefs.language!='en':
                translator=QTranslator(app)
                if translator.load('qtbase_'+self.prefs.language,QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
                    app.installTranslator(translator); app.arena_translator=translator
                else:translator.deleteLater()
            app.arena_language=self.prefs.language
        font=QFont(app.arena_native_font)
        font.setPointSize(self.prefs.font_size or DEFAULT_FONT_SIZE)
        # Avoid replacing styles on ordinary font/language changes.
        target=self.prefs.theme
        theme_changed=getattr(app,'arena_theme',None)!=target
        if theme_changed:
            if target=='system':
                style=QStyleFactory.create(app.arena_native_style)
                if style is not None:app.setStyle(style)
                pal=QPalette(app.arena_native_palette)
            else:
                if app.style().objectName().lower()!='fusion':app.setStyle('Fusion')
                window,base,alternate,header,text,border,selection,selected=PALETTES[target]
                pal=QPalette()
                for role,value in [('Window',window),('Base',base),('AlternateBase',alternate),('Button',header),('WindowText',text),('Text',text),('ButtonText',text),('Mid',border),('Midlight',border),('Highlight',selection),('HighlightedText',selected),('ToolTipBase',base),('ToolTipText',text),('Light',header),('Dark',border),('Link',selection)]:
                    pal.setColor(getattr(QPalette.ColorRole,role),QColor(value))
                for role in ('WindowText','Text','ButtonText'):
                    disabled=QColor(text); disabled.setAlpha(135)
                    pal.setColor(QPalette.ColorGroup.Disabled,getattr(QPalette.ColorRole,role),disabled)
            # Keep the intended palette separately from Qt's possibly stale
            # widget palettes; explicitly refresh existing child widgets.
            app.arena_target_palette=QPalette(pal)
            app.setPalette(pal)
            QPixmapCache.clear()
            app.arena_theme=target
        self.sync_widget_palettes()
        app.setFont(font)
        self.setFont(font)
        self.sync_widget_fonts()
        if theme_changed:
            # Refresh the style cache after palette and font propagation.
            QPixmapCache.clear()
    def sync_widget_fonts(self):
        # Keep each widget's font family/weight (including monospace), but
        # enforce the selected point size rather than a native class default.
        size=self.prefs.font_size or DEFAULT_FONT_SIZE
        for widget in [self]+self.findChildren(QWidget):
            font=QFont(widget.font())
            font.setPointSize(size); widget.setFont(font)
    def sync_widget_palettes(self):
        app=QApplication.instance()
        palette=QPalette(app.arena_target_palette)
        # A QScrollArea viewport and a styled widget can retain local palette
        # roles. Refresh all current widgets, including existing dialogs and
        # table headers, rather than only the outer window.
        widgets=[self]+self.findChildren(QWidget)
        for widget in widgets:
            widget.ensurePolished()
            widget.setPalette(QPalette(palette))
            widget.update()
        # Apply table-specific styling after propagating the common palette
        # to their child viewports and headers.
        for widget in widgets:
            if isinstance(widget,ArenaTable):widget.apply_theme_colours()

    def select_initial_language(self,index):
        self.update_preferences(replace(self.prefs,language=self.quick_language.itemData(index)))
    def update_preferences(self,prefs):
        self.prefs=prefs; self.apply_appearance(); prefs.save(self.settings)
        self.first_preferences=False; self.quick_language.hide()
        for widget in self.findChildren(QWidget)+self.findChildren(QAction):
            source=widget.property('arena_source')
            if source is not None:marked(widget,source)
        for t in (self.ready,self.live,self.away):
            t.setFont(QApplication.font()); t.horizontalHeader().setFont(QApplication.font())
            t.setHorizontalHeaderLabels([tr(h) for h in t.source_headers]); t.verticalHeader().setDefaultSectionSize(row_height(t)); t.measure_columns()
        self.split.handle(1).setToolTip(tr(self.split_tip))
        self.set_layout_mode(prefs.layout)
        self.set_tools_columns(self.tool_columns,force=True)
        self.align_tools()
        if self.t:self.refresh(force=True)
        else:
            self.setWindowTitle(f'{NAME} v{VERSION} — {tr("Geen toernooi geopend")}')
            for i,b in enumerate(self.column_buttons):b.setText(tr('Optie {n} paren',n=i+1))
        if not self.manual_layout:self.layout_timer.start(0)
        else:self.adapt_tools()
        self.match_splitter_background()
        self.sync_widget_palettes()
        self.match_tools_background()
        self.match_pair_buttons()
        QPixmapCache.clear()
        self.ready_heading.refresh(); self.layout_timer.start(0)
    def change_font(self,delta):
        size=self.prefs.font_size or DEFAULT_FONT_SIZE
        self.update_preferences(replace(self.prefs,font_size=max(8,min(24,size+delta))))
    def about(self):
        dialog=self.make_about_dialog()
        try:dialog.exec()
        finally:dialog.deleteLater()

    def make_about_dialog(self):
        """No network requests: links open only when the user clicks them."""
        d=QDialog(self); d.setWindowTitle(tr('Over Arena Pairing')); d.setWindowIcon(arena_icon())
        layout=QVBoxLayout(d)
        center=Qt.AlignmentFlag.AlignHCenter
        icon=QLabel(); icon.setPixmap(arena_icon().pixmap(64,64)); layout.addWidget(icon,0,center)
        title=QLabel(NAME); font=QFont(title.font()); font.setBold(True); font.setPointSize(font.pointSize()+4); title.setFont(font); layout.addWidget(title,0,center)
        for text in (tr('Versie {version}',version=VERSION),DESCRIPTION,MOTTO):
            item=QLabel(text); item.setWordWrap(True); item.setAlignment(center); layout.addWidget(item)
        colour=about_link_color(QApplication.instance().arena_target_palette.color(QPalette.ColorRole.Window)).name()
        def link_label(name,url,prefix=''):
            link=QLabel(f'{prefix}<a href="{url}" style="color:{colour};">{name}</a>')
            link.setTextFormat(Qt.TextFormat.RichText); link.setOpenExternalLinks(True)
            link.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction); link.setAlignment(center)
            return link
        license_label=link_label('GNU GPL v3',GPL_URL,tr('Opensourcesoftware')+' — ')
        license_label.setWordWrap(True); layout.addWidget(license_label)
        layout.addWidget(link_label("Qt / PySide6 / Shiboken6 — LGPL v3", "https://www.gnu.org/licenses/lgpl-3.0.html"))
        warranty=QLabel(tr('Dit programma wordt geleverd zonder garantie.')); warranty.setWordWrap(True); warranty.setAlignment(center); layout.addWidget(warranty)
        layout.addWidget(link_label(tr('Projectwebsite en broncode'),PROJECT_URL))
        for name,url,kind in (('GitHub Sponsors',SPONSORS_URL,'heart'),('Ko-fi',KOFI_URL,'coffee')):
            row=QHBoxLayout(); row.addStretch(1)
            symbol=QLabel(); symbol.setObjectName('aboutSponsor_'+kind)
            symbol.setPixmap(sponsor_pixmap(kind,max(18,symbol.fontMetrics().height())))
            row.addWidget(symbol); row.addWidget(link_label(name,url)); row.addStretch(1); layout.addLayout(row)
        layout.addWidget(button('Sluiten',d.accept)); d.setMinimumWidth(380)
        return d

    def preferences_dialog(self):
        d=QDialog(self); d.setWindowTitle(tr('Instellingen')); form=QFormLayout(d)
        lang=combo(LANGUAGE_NAMES,self.prefs.language)
        size=QSpinBox(); size.setRange(8,24); size.setSuffix(' pt'); size.setValue(self.prefs.font_size or DEFAULT_FONT_SIZE)
        theme=combo([(tr(v),k) for k,v in THEMES.items()],self.prefs.theme)
        auto_board=QCheckBox(); auto_board.setChecked(self.prefs.auto_board)
        auto_board.setToolTip(tr('Gebruik het laagste vrije bordnummer bij nieuwe paringen.'))
        form.addRow(tr('Taal'),lang); form.addRow(tr('Lettergrootte'),size); form.addRow(tr('Kleurstelling'),theme)
        form.addRow(tr('Bordnummers automatisch toekennen'),auto_board)
        buttons=QDialogButtonBox(); apply=buttons.addButton(tr('Toepassen'),QDialogButtonBox.ButtonRole.AcceptRole); cancel=buttons.addButton(tr('Annuleer'),QDialogButtonBox.ButtonRole.RejectRole)
        defaults=buttons.addButton(tr('Standaardwaarden'),QDialogButtonBox.ButtonRole.ResetRole)
        apply.clicked.connect(d.accept); cancel.clicked.connect(d.reject)
        def reset():lang.setCurrentIndex(lang.findData('nl')); size.setValue(DEFAULT_FONT_SIZE); theme.setCurrentIndex(theme.findData('system')); auto_board.setChecked(False)
        defaults.clicked.connect(reset); form.addRow(buttons)
        if d.exec()==QDialog.DialogCode.Accepted:
            self.update_preferences(replace(self.prefs,language=lang.currentData(),font_size=size.value(),theme=theme.currentData(),auto_board=auto_board.isChecked()))
    def tools_height(self,cols):
        buttons=list(self.action_buttons.values()); rows=(len(buttons)+cols-1)//cols
        return rows*max(b.minimumHeight() for b in buttons)+(rows-1)*self.tools_grid.spacing()
    def set_tools_columns(self,cols,force=False):
        if cols==self.tool_columns and not force:return
        self.tool_columns=cols
        buttons=list(self.action_buttons.values())
        for b in buttons:
            self.tools_grid.removeWidget(b)
            b.setFixedHeight(max(20,b.fontMetrics().height()+4))
        for i,b in enumerate(buttons):self.tools_grid.addWidget(b,i//cols,i%cols)
        width=cols*max(b.sizeHint().width() for b in buttons)+(cols-1)*self.tools_grid.spacing()
        self.tools.setFixedWidth(width+self.tools.verticalScrollBar().sizeHint().width()+2)
    def align_tools(self):
        self.tools_layout.setContentsMargins(0,self.live_caption.sizeHint().height()+max(0,self.live_panel.layout().spacing()),0,0)
    def match_pair_buttons(self):
        # Disabled pairing buttons must also follow the new theme.
        target=self.prefs.theme
        if target=='system':rule=''
        else:
            _,_,_,header,text,border,selection,selected=PALETTES[target]
            disabled=QColor(*[(a+b)//2 for a,b in zip(QColor(text).getRgb()[:3],QColor(header).getRgb()[:3])]).name()
            rule=(f'QPushButton {{ background-color: {header}; color: {text}; '
                  f'border: 1px solid {border}; border-radius: 2px; padding: 2px; }} '
                  f'QPushButton:disabled {{ color: {disabled}; }} '
                  f'QPushButton:pressed {{ background-color: {selection}; color: {selected}; }} '
                  f'QPushButton:focus {{ border: 1px solid {selection}; }}')
        for b in self.column_buttons:
            if b.styleSheet()!=rule:b.setStyleSheet(rule)
            b.update()
    def match_splitter_background(self):
        # QStyleSheetStyle can cache palette(...) colours across style changes.
        # Resolve the selected theme independently of the splitter's local palette.
        palette=QApplication.instance().arena_target_palette
        band=palette.color(QPalette.ColorRole.Midlight).name()
        window=palette.color(QPalette.ColorRole.Window).name()
        rule=(f'QSplitter::handle:vertical {{ background-color: {band}; '
              f'border-top: 3px solid {window}; border-bottom: 3px solid {window}; }}')
        if self.split.styleSheet()!=rule:self.split.setStyleSheet(rule)
        self.split.handle(1).update()
    def match_tools_background(self):
        # Read the selected theme, not the central widget's palette: Qt can
        # propagate application palette changes to children after this call.
        # Reading the central widget here made all three containers lag one theme.
        app=QApplication.instance()
        target=self.prefs.theme
        colour=(app.arena_native_palette.color(QPalette.ColorRole.Window)
                if target=='system' else QColor(PALETTES[target][0]))
        widgets=(self.tools_panel,self.tools.viewport(),self.tools_widget)
        for widget in widgets:
            rule=f'QWidget#{widget.objectName()} {{ background-color: {colour.name()}; }}'
            if widget.styleSheet()!=rule:widget.setStyleSheet(rule)
        for widget in widgets:
            widget.ensurePolished()
            widget.setBackgroundRole(QPalette.ColorRole.Window)
            palette=QPalette(widget.palette()); palette.setColor(QPalette.ColorRole.Window,colour)
            widget.setPalette(palette)
            # With a valid stylesheet background Qt paints it itself; do not
            # force autoFillBackground (Qt disables it for such widgets).
    def adapt_tools(self):
        self.align_tools()
        # Resolve the nested layouts before deciding whether one column fits.
        self.bottom_panel.layout().activate()
        self.tools_layout.activate()
        self.set_tools_columns(action_columns(self.tools.viewport().height(),self.tools_height(1)))
    def bottom_controls_height(self):
        self.align_tools()
        outer=self.bottom_panel.layout().contentsMargins()
        inner=self.tools_layout.contentsMargins()
        # Reserve the actual layout margins and a small clearance so that
        # an exact fit does not depend on Qt style/splitter pixel rounding.
        return (self.tools_height(2)+outer.top()+outer.bottom()+inner.top()+inner.bottom()
                +2*self.tools.frameWidth()+2)
    def split_moved(self,*args):
        if self.layout_mode!='combined':return
        if not self.setting_split:self.manual_layout=True; self.layout_timer.stop()
        self.adapt_tools()
    def reset_layout(self):
        if self.layout_mode=='combined':self.manual_layout=False; self.layout_timer.start(0)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'action_buttons'):
            if self.layout_mode!='combined' or not self.manual_layout:self.layout_timer.start(0)
            elif hasattr(self,'bottom_panel'):self.adapt_tools()
    @staticmethod
    def table_height(t):
        return t.horizontalHeader().height()+t.verticalHeader().defaultSectionSize()*t.rowCount()+2*t.frameWidth()+ (t.horizontalScrollBar().sizeHint().height() if t.horizontalScrollBar().isVisible() else 0)
    def auto_layout(self):
        if self.layout_mode!='combined':
            if self.bottom_panel.isVisible():self.adapt_tools()
            return
        if self.manual_layout:return
        # On a visible splitter its allocated panel sizes are authoritative:
        # the nominal handle width need not equal all space lost to the style.
        available=(sum(self.split.sizes()) if self.split.isVisible()
                   else max(0,self.split.contentsRect().height()-self.split.handleWidth()))
        if not available:return
        bottom_controls=self.bottom_controls_height()
        top_min=max(0,self.top_panel.minimumSizeHint().height()); bottom_min=max(0,self.bottom_panel.minimumSizeHint().height())
        heading_height=self.ready_heading.heightForWidth(self.ready_heading.width())
        if heading_height<0:heading_height=self.ready_heading.sizeHint().height()
        top_want=max(top_min,heading_height+self.ready_actions.sizeHint().height()+2*self.top_panel.layout().spacing()+self.table_height(self.ready)+3)
        # The sidebar's eight controls should be visible when space allows.
        bottom_want=max(bottom_min,self.live_caption.sizeHint().height()+self.live_panel.layout().spacing()+self.table_height(self.live)+8,bottom_controls)
        if not self.away_panel.isHidden():bottom_want=max(bottom_want,self.table_height(self.away)+60)
        if (self.t is None or (self.last is not None and not any(self.last.counts))) and available>=top_min+bottom_min:
            top=max(top_min,min(available-bottom_min,available//2))
            sizes=[top,available-top]
        else:
            sizes=combined_panel_sizes(available,top_min,bottom_min,top_want,bottom_want,bottom_controls,
                                       has_ready=bool(self.ready.rowCount()),
                                       has_live=bool(self.live.rowCount()),
                                       has_away=bool(self.away.rowCount()))
        self.setting_split=True
        try:self.split.setSizes(sizes)
        finally:self.setting_split=False
        self.adapt_tools()
    def error(self,e): SilentMessage.warning(self,NAME,error_text(e))
    def require(self):
        if self.t is None: self.error('Open of maak eerst een toernooi.'); return False
        return True
    def run(self,fn,*,live_only=False):
        if not self.require():return False
        try: fn(); self.refresh(live_only=live_only); self.check_backup(); return True
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e: self.error(e); return False
    def check_backup(self):
        w=self.t.backup_warning if self.t else None
        if w and w!=self.warned: self.warned=w; self.error(w)
        elif not w:self.warned=None
    def install(self,t):
        self.clear_ready_name()
        if self.t:self.t.close()
        self.t=t; self.last=None; self.latest_pair_ids=(); self.warned=None; self.manual_layout=False; self.refresh(force=True); self.check_backup()
    def new(self):
        name=QLineEdit(tr('Schaaktoernooi {date}',date=datetime.now().strftime('%d-%m-%Y')))
        name.setMinimumWidth(min(name.fontMetrics().horizontalAdvance('M'*36),
                                 int(self.screen().availableGeometry().width()*0.60)))
        name.selectAll()
        name.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        system=combo([(tr('Clubschaal 1–10'),'club'),(tr('Elo-rating'),'elo')],self.prefs.last_rating_system)
        if not fields('Nieuw toernooi',[('Naam',name),('Speelsterktesysteem',system)],self):return
        path,_=QFileDialog.getSaveFileName(self,tr('Nieuw toernooibestand'),str(Path.cwd()/f'arena-{datetime.now():%Y-%m-%d}.arena'),'Arena Pairing (*.arena)')
        if not path:return
        if not path.lower().endswith('.arena'):path+='.arena'
        try:
            self.install(Tournament.create(path,name.text(),rating_system=system.currentData()))
            self.prefs=replace(self.prefs,last_rating_system=system.currentData())
            self.prefs.save(self.settings)
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e:self.error(e)
    def open(self):
        path,_=QFileDialog.getOpenFileName(self,tr('Toernooi openen'),str(Path.cwd()),tr('Arena Pairing (*.arena);;Alle bestanden (*)'))
        if not path:return
        try:
            self.install(Tournament(path)); s=self.t.state()
            if s.phase!='Closed': SilentMessage.information(self,tr('Toernooi hervat'),tr('Controleer de Ready-lijst en de lopende partijen. Registreer eventueel tijdens de onderbreking afgewerkte partijen.'))
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e:self.error(e)
    def rename_tournament(self):
        if not self.require():return
        old=self.t.state().name
        name=QLineEdit(old)
        name.setMinimumWidth(min(name.fontMetrics().horizontalAdvance('M'*36),
                                 int(self.screen().availableGeometry().width()*0.60)))
        name.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        name.selectAll()
        if fields('Toernooi hernoemen…',[('Naam',name)],self) and name.text().strip()!=old:
            self.run(lambda:self.t.rename(name.text()))
    def tick(self):
        if not self.t or QApplication.activeModalWidget() or QApplication.activePopupWidget() or QApplication.mouseButtons()!=Qt.MouseButton.NoButton:return
        try:
            self.refresh()
            if not self.t.backup_warning:self.statusBar().clearMessage(); self.statusBar().hide()
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e:self.statusBar().showMessage(tr('Verversen mislukt: {error}',error=error_text(e))); self.statusBar().show()
    def update_action_availability(self,state=None):
        present=state is not None
        self.phase_action.setEnabled(present)
        self.rename_action.setEnabled(present)
        self.import_action.setEnabled(present and state.phase!='Closed')
        self.export_action.setEnabled(present and bool(state.players))
        self.fide_action.setEnabled(present and state.phase!='Closed' and state.rating_system=='elo')
        self.backup_action.setEnabled(present)
        self.print_menu.setEnabled(present)
        for kind,a in self.print_actions.items():
            available=present
            if kind=='new':available=present and bool(new_games(state,self.latest_pair_ids))
            elif kind in ('standings','players','player'):available=present and bool(state.players)
            elif kind=='live':available=present and any(g.status=='Playing' for g in state.games.values())
            elif kind=='history':available=present and bool(state.games)
            a.setEnabled(available)
        for a in self.extra_actions:a.setEnabled(present and (state.phase!='Closed' or a.property('arena_source') not in ('Speler toevoegen','Manueel paren')))

    def refresh(self,force=False,*,live_only=False):
        s=self.t.state()
        self.update_action_availability(s)
        v=replace(self.last,live=live_rows(s)) if live_only and self.last is not None and not force else build_view(s,self.t.clock())
        if not force and v==self.last:return
        previous=self.last
        self.last=v; self.setWindowTitle(f'{NAME} v{VERSION} — {v.name} — {v.phase}')
        self.counts.show()
        self.counts.setText(tr('Ready: {r}    Playing: {p}    Pauze: {a}    Gestopt: {s}',r=v.counts[0],p=v.counts[1],a=v.counts[2],s=v.counts[3]))
        self.ready_heading.refresh(); self.update_layout_labels()
        rows=[]
        for p in v.ready:
            slots=[('',None)]*4
            for o in p.options: slots[o.column]=(o.cell,(p.id,o.id))
            rows.append([(NameCell(p.name,p.base),p.id),(p.recent,p.id)]+slots)
        for col,b in enumerate(self.column_buttons):
            n=len(v.columns[col]); b.setText(tr('Optie {n} paren ({count})',n=col+1,count=n)); b.setEnabled(n>0)
        if force or previous is None or v.ready != previous.ready:
            fill(self.ready,rows)
            for i in range(self.ready.rowCount()):
                item=self.ready.item(i,0)
                item.setToolTip(item.toolTip()+'\n'+tr('Klik voor spelersoverzicht; dubbelklik voor Spelersbeheer.'))
                self.ready.item(i,1).setToolTip(tr('Klik voor onmiddellijk spelersoverzicht.'))
                for c in range(2,self.ready.columnCount()):
                    option=self.ready.item(i,c)
                    if option.data(ROLE):option.setToolTip(option.toolTip()+'\n'+tr('Rechtsklik voor spelersoverzichten.'))
        if force or previous is None or v.live != previous.live:
            fill(self.live,[[(x,g.id) for x in (g.white_cell,g.black_cell,g.board,g.start,'Plays')] for g in v.live])
            for i in range(self.live.rowCount()):
                item=self.live.item(i,4); item.setText('Plays ▾'); item.setToolTip(tr('Klik om een uitslag te kiezen of te annuleren.'))
            self.live.measure_columns()
            self.live_panel.setMinimumWidth(max(365,150+sum(self.live.content_widths[2:])+self.live.verticalScrollBar().sizeHint().width()+2*self.live.frameWidth()+2))
        if force or previous is None or v.away != previous.away or v.phase!=previous.phase:
            editable=s.phase!='Closed'
            fill(self.away,[[(n,i),(st+(' ▾' if editable else ''),i)] for i,n,st in v.away])
            for i in range(self.away.rowCount()):
                item=self.away.item(i,0)
                item.setToolTip(item.toolTip()+'\n'+tr('Klik voor spelersoverzicht; dubbelklik voor Spelersbeheer.'))
                if editable:self.away.item(i,1).setToolTip(tr('Klik om de status te wijzigen.'))
            # Reserve the full translated status column plus a usable name column,
            # including the frame and possible vertical scrollbar. The name
            # may elide, but its tooltip retains the full text.
            self.away_panel.setMinimumWidth(max(180,self.away.away_name_minimum()+self.away.content_widths[1]
                +self.away.verticalScrollBar().sizeHint().width()+2*self.away.frameWidth()+2))
        self.away_panel.setVisible(bool(v.away))
        counts_changed=previous is None or (len(v.ready),len(v.live),len(v.away))!=(len(previous.ready),len(previous.live),len(previous.away))
        if counts_changed and self.layout_mode=='combined' and not self.manual_layout:
            self.auto_layout(); self.layout_timer.start(0)
        elif counts_changed and self.bottom_panel.isVisible():self.adapt_tools()
        if not self.t.backup_warning:self.statusBar().clearMessage(); self.statusBar().hide()
    def selected(self,t):
        item=t.currentItem()
        if item is None or not item.data(ROLE):self.error('Selecteer eerst een rij.');return None
        return item.data(ROLE)
    def add(self):
        self.add_player(self)
    def add_player(self,parent,*,name='',rating=None):
        if not self.require():return False
        system=self.t.state().rating_system
        n=QLineEdit(name)
        n.setMinimumWidth(n.fontMetrics().horizontalAdvance("abcdefghijklmnopqrstuvwxyzABCD")+16)
        b=rating_widget(system,rating)
        if fields('Speler toevoegen',[('Naam',n),(strength_caption(system),b)],parent,validate=b.value):
            return self.run(lambda:self.t.add(n.text(),b.value()))
        return False
    def find_fide_player(self):
        if not self.require():return
        s=self.t.state()
        if s.rating_system!='elo' or s.phase=='Closed':return
        d=FideSearchDialog(self,self.fide_path)
        accepted=d.exec()==QDialog.DialogCode.Accepted
        self.fide_path=d.path; player=d.player
        if accepted and player is not None:
            self.add_player(self,name=player.name,rating=player.rating)
    def import_players(self):
        if not self.require():return
        if self.t.state().phase=='Closed':self.error('Toernooi is afgesloten'); return
        path,_=QFileDialog.getOpenFileName(self,tr('Spelers laden…'),str(Path.cwd()),tr('Spelersbestanden (*.csv *.arena);;CSV (*.csv);;Arena Pairing (*.arena)'))
        if not path:return
        try:
            records=load_players(path)
            state=self.t.state(); dialog=ImportPlayersDialog(self,records,state)
            if dialog.exec()==QDialog.DialogCode.Accepted:
                self.run(lambda:self.t.add_many(dialog.selected_players()))
        except (ArenaError,sqlite3.Error,OSError,ValueError,csv.Error) as e:self.error(e)
    def export_players(self):
        if not self.require():return
        path,_=QFileDialog.getSaveFileName(self,tr('Spelerslijst opslaan…'),str(Path.cwd()/'clubspelers.csv'),'CSV (*.csv)')
        if not path:return
        if not path.lower().endswith('.csv'):path+='.csv'
        try:save_players(path,records_from_state(self.t.state()))
        except (ArenaError,OSError,ValueError,csv.Error) as e:self.error(e)

    def clear_ready_name(self):
        self.ready_name_timer.stop(); self.pending_ready_name=None

    def ready_click(self,r,c):
        self.clear_ready_name()
        it=self.ready.item(r,c); data=it.data(ROLE) if it else None
        if c==0 and data and self.t is not None:
            # Wait out the system's double-click interval before opening a modal.
            self.pending_ready_name=(self.t,data,self.ready)
            self.ready_name_timer.start(QApplication.doubleClickInterval()+30)
        elif c==1 and data and self.t is not None:
            self.open_ready_player(self.t,data,always_overview=True)
        elif c>=2 and data and isinstance(data,(list,tuple)):self.confirm_pair(*data,manual=False)

    def ready_option_menu(self,position):
        """Inspect either player's completed games without changing the pairing."""
        self.clear_ready_name()
        item=self.ready.itemAt(position); tournament=self.t
        if item is None or item.column()<2 or tournament is None:return
        data=item.data(ROLE)
        if not isinstance(data,(list,tuple)) or len(data)!=2:return
        state=tournament.state(); a,b=data
        if any(ident not in state.players or state.member(ident).status!='Ready' for ident in (a,b)):return
        menu=QMenu(self.ready)
        for ident in (a,b):
            action=menu.addAction(tr('Spelersoverzicht')+' — '+state.member(ident).name); action.setData(ident)
        chosen=execute_table_menu(menu,self.ready.viewport().mapToGlobal(position))
        ident=chosen.data() if chosen is not None else None
        menu.deleteLater()
        if self.t is tournament and ident in (a,b):self.open_ready_player(tournament,ident,always_overview=True)

    def ready_double_click(self,r,c):
        if c!=0:return
        self.clear_ready_name()
        it=self.ready.item(r,0); ident=it.data(ROLE) if it else None
        if ident and self.t is not None:self.open_ready_player(self.t,ident,edit=True)

    def open_pending_ready_name(self):
        pending=self.pending_ready_name; self.clear_ready_name()
        if pending is None or QApplication.activeModalWidget() or QApplication.activePopupWidget():return
        tournament,ident,source=pending
        item=source.currentItem()
        if item is not None and item.column()==0 and item.data(ROLE)==ident:
            if source is self.ready:self.open_ready_player(tournament,ident)
            elif source is self.away and source.isVisible():self.open_away_player(tournament,ident)

    def open_ready_player(self,tournament,ident,*,edit=False,always_overview=False):
        if self.t is not tournament or self.t is None:return
        s=self.t.state(); p=s.players.get(ident)
        if p is None or p.status!='Ready':return
        if edit or (not p.games and not always_overview):self.manage_player(ident)
        else:self.show_player_overview(ident)

    def away_click(self,r,c):
        self.clear_ready_name()
        item=self.away.item(r,c); ident=item.data(ROLE) if item else None
        if not ident or self.t is None:return
        if c==0:
            self.pending_ready_name=(self.t,ident,self.away)
            self.ready_name_timer.start(QApplication.doubleClickInterval()+30)
        elif c==1:self.open_away_status_menu(r)

    def away_double_click(self,r,c):
        if c!=0:return
        self.clear_ready_name()
        item=self.away.item(r,0); ident=item.data(ROLE) if item else None
        if ident and self.t is not None:self.open_away_player(self.t,ident,edit=True)

    def open_away_player(self,tournament,ident,*,edit=False):
        if self.t is None or self.t is not tournament:return
        p=self.t.state().players.get(ident)
        if p is None or p.status not in ('Paused','Stopped'):return
        if edit or not p.games:self.manage_player(ident)
        else:self.show_player_overview(ident)

    def open_away_status_menu(self,row):
        item=self.away.item(row,1)
        if item is None or self.t is None:return
        ident=item.data(ROLE); tournament=self.t
        state=tournament.state(); p=state.players.get(ident)
        if state.phase=='Closed' or p is None or p.status not in ('Paused','Stopped'):return
        for status,a in self.away_status_actions.items():a.setChecked(status==p.status)
        pos=self.away.viewport().mapToGlobal(self.away.visualItemRect(item).bottomLeft())
        chosen=execute_table_menu(self.away_status_menu,pos)
        if chosen is not None:self.away_status_choice(tournament,ident,chosen.data())

    def away_status_choice(self,tournament,ident,status):
        # Never change a different tournament or a player who left this list.
        if self.t is None or self.t is not tournament or status not in self.away_status_actions:return
        state=tournament.state(); p=state.players.get(ident)
        if state.phase=='Closed' or p is None or p.status not in ('Paused','Stopped') or p.status==status:return
        self.run(lambda:tournament.set_status(ident,status))

    def show_player_overview(self,ident):
        s=self.t.state(); dialog=PlayerOverviewDialog(self,player_overview(s,ident),s.rating_system)
        dialog.player_id=ident; dialog.print_button.setEnabled(True)
        dialog.exec(); edit=dialog.edit_requested
        dialog.games.shutdown(); dialog.deleteLater()
        if edit:self.manage_player(ident)
    def record_pairing(self,fn):
        # Only successful commits replace the last confirmed pairing/batch.
        ids=fn(); self.latest_pair_ids=(ids,) if isinstance(ids,int) else tuple(ids)
        return ids
    def pair_column(self,col):
        # Capture the exact plan currently displayed, never silently recompute it.
        if self.last is None or not self.last.columns[col]:return
        pairs=self.last.columns[col]
        self.run(lambda:self.record_pairing(lambda:self.t.pair_column(pairs,auto_board=self.prefs.auto_board)))
    def manual(self):
        if not self.require():return
        try:
            s=self.t.state()
            if s.phase=='Closed':return
            if sum(p.status=='Ready' for p in s.players.values())<2:
                self.error('Minstens twee Ready-spelers nodig.');return
            d=ManualPairingDialog(self,s,self.prefs.auto_board)
            try:
                if d.exec()==QDialog.DialogCode.Accepted:
                    a,b=d.first.currentData(),d.second.currentData()
                    white,board=d.colour.currentData(),d.board.value() or None
                    self.run(lambda:self.record_pairing(lambda:self.t.pair(a,b,manual=True,white=white,board=board,auto_board=self.prefs.auto_board)))
            finally:d.deleteLater()
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e:self.error(e)
    def confirm_pair(self,a,b,manual):
        try:
            s=self.t.state(); p,q=s.member(a),s.member(b)
            color=combo(pairing_colour_items(s,a,b))
            occupied=s.occupied_boards()
            board=board_widget(next_free_board(occupied) if self.prefs.auto_board else None,occupied=occupied)
            info=pairing_info(f'{label(p)} – {label(q)}\n'+pairing_history_text(s,a,b))
            if fields('Paring vastleggen',[('',info),('Wit – zwart',color),('Bord',board)],self):
                self.run(lambda:self.record_pairing(lambda:self.t.pair(a,b,manual=manual,white=color.currentData(),board=board.value() or None,auto_board=self.prefs.auto_board)))
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e:self.error(e)
    def live_click(self,row,col):
        if col==2:
            self.live.setCurrentCell(row,col); self.board()
        elif col==4:self.open_result_menu(row)
    def open_result_menu(self,row):
        item=self.live.item(row,4)
        if item is None or self.t is None:return
        game=item.data(ROLE); tournament=self.t
        pos=self.live.viewport().mapToGlobal(self.live.visualItemRect(item).bottomLeft())
        chosen=execute_table_menu(self.result_menu,pos)
        if chosen is not None:self.live_choice(game,chosen.data(),tournament)
    def live_double_click(self,row,col):
        if col in (0,1,3):
            self.live.setCurrentCell(row,col); self.finish()
    def live_id(self):return self.selected(self.live) if self.require() else None
    def finish(self):
        g_id=self.live_id()
        if g_id is None:return
        s=self.t.state(); g=s.game(g_id); w,k=s.member(g.white),s.member(g.black)
        result=combo([(tr('Kies uitslag'),None),('1–0','1-0'),('½–½','1/2-1/2'),('0–1','0-1')]); ws=status_combo(w.after_game); bs=status_combo(k.after_game)
        if fields('Uitslag registreren',[(f'{label(w)} – {label(k)}',result),(tr('{name} daarna',name=label(w)),ws),(tr('{name} daarna',name=label(k)),bs)],self):
            if result.currentData() is None:self.error('Kies eerst een uitslag.');return
            self.run(lambda:self.t.finish(g_id,result.currentData(),white_status=ws.currentData(),black_status=bs.currentData()))
    def live_choice(self,game,action,tournament):
        if self.t is None or self.t is not tournament:return
        if action not in {value for _,value in LIVE_ACTIONS}:return
        try:
            current=self.t.state().games.get(game)
            if current is None or current.status!='Playing':return
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e:
            self.error(e); return
        if action=='abort':
            if not SilentMessage.question(self,tr('Paring annuleren'),tr('Paring annuleren zonder uitslag?')):return
            self.run(lambda:self.t.cancel(game))
        else:
            # Respect statuses already requested via Spelersbeheer.
            self.run(lambda:self.t.finish(game,action))
    def swap(self):
        g=self.live_id()
        if g is None:return
        s=self.t.state(); game=s.game(g)
        w,k=label(s.member(game.white)),label(s.member(game.black))
        question=tr('Kleuren wisselen?\n\nWit: {white} → {black}\nZwart: {black} → {white}',white=w,black=k)
        if SilentMessage.question(self,tr('Kleuren wisselen'),question):
            self.run(lambda:self.t.swap(g),live_only=True)
    def board(self):
        g=self.live_id()
        if g is None:return
        s=self.t.state(); w=board_widget(s.game(g).board,s.occupied_boards(g))
        if fields('Bordnummer',[('Bord',w)],self):self.run(lambda:self.t.set_board(g,w.value() or None),live_only=True)
    def cancel(self):
        g=self.live_id()
        if g is not None and SilentMessage.question(self,tr('Paring annuleren'),tr('Paring annuleren zonder uitslag?')):self.run(lambda:self.t.cancel(g))
    def manage(self):
        self.manage_player()
    def manage_player(self,ident=None):
        self.clear_ready_name()
        if not self.require():return
        dialog=ManagePlayersDialog(self,ident); dialog.exec()
        dialog.players.shutdown(); dialog.deleteLater()
    def phase(self):
        if not self.require():return
        s=self.t.state(); c=combo([(tr(v),k) for k,v in PHASE.items()],s.phase)
        if fields('Toernooifase',[('Fase',c)],self) and c.currentData()!=s.phase:self.run(lambda:self.t.phase(c.currentData()))
    def preview_report(self,report,parent=None):
        d=ReportDialog(parent or self,report)
        try:d.exec()
        finally:
            from shiboken6 import delete
            delete(d)  # Destroy the preview before releasing its QPrinter.
    def print_kind(self,kind,parent=None,*,ident=None):
        if not self.require():return
        try:
            s=self.t.state()
            if kind=='new' and not new_games(s,self.latest_pair_ids):return
            if kind=='player' and ident is None:
                if not s.players:return
                d=PlayerPrintSelectionDialog(parent or self,s.players.values(),s.rating_system)
                try:
                    if d.exec()!=QDialog.DialogCode.Accepted:return
                    selected=d.selected_ids()
                finally:d.deleteLater()
                if not selected:return
                self.preview_report(build_player_reports(s,selected,self.t.clock()),parent); return
            self.preview_report(build_report(s,kind,self.t.clock(),latest=self.latest_pair_ids,player=ident),parent)
        except (ArenaError,sqlite3.Error,OSError,ValueError,RuntimeError) as e:self.error(e)
    def show_table(self,title,headers,rows,extra=None):
        d=QDialog(self); d.setWindowTitle(tr(title)); d.resize(850,450); l=QVBoxLayout(d)
        stretch,centred={'Klassement':((1,),(0,2,3)), 'Partijhistoriek':((1,2),(0,3,4,5,6))}.get(title,(None,()))
        t=table(headers,stretch=stretch,centred=centred); l.addWidget(t)
        if title=='Klassement':enable_standings_sorting(t,rows)
        else:fill(t,rows)
        bar=QHBoxLayout(); l.addLayout(bar)
        if extra:bar.addWidget(button(extra[0],lambda:extra[1](t,d)))
        if title in ('Klassement','Partijhistoriek'):
            bar.addWidget(button('Afdrukken…',lambda:self.print_kind('standings' if title=='Klassement' else 'history',d)))
        bar.addWidget(button('Sluiten',d.accept),1)
        d.exec(); t.shutdown(); d.deleteLater()
    def standings(self):
        if not self.require():return
        rows=[[(v,ident) for v in vals] for ident,*vals in standings_rows(self.t.state())]
        self.show_table('Klassement',['Plaats','Naam','Gespeeld','W / R / V'],rows)
    def history(self):
        if not self.require():return
        s=self.t.state(); rows=[]
        for g in s.games.values():
            result=RESULT[g.result] if g.status=='Finished' else (tr('Geannuleerd') if g.status=='Cancelled' else tr('Lopend'))
            rows.append([(v,g.id) for v in (g.id,name_cell(s.member(g.white)),name_cell(s.member(g.black)),result,datetime.fromtimestamp(g.start).strftime('%H:%M:%S'),duration((g.end if g.end is not None else self.t.clock())-g.start),g.board or '')])
        def correct(t,d):
            i=self.selected(t)
            if i is None:return
            g=self.t.state().game(i)
            if g.status!='Finished':self.error('Kies een afgewerkte partij.');return
            c=combo([(RESULT[x],RESULT_KEY[x]) for x in (2,1,0)],RESULT_KEY[g.result])
            if fields('Uitslag corrigeren',[('Nieuwe uitslag',c)],d) and c.currentData()!=RESULT_KEY[g.result]:
                if self.run(lambda:self.t.correct(i,c.currentData())):d.accept()
        self.show_table('Partijhistoriek',['Nr','Wit','Zwart','Uitslag','Start','Duur','Bord'],rows,('Uitslag corrigeren',correct))
    def log(self):
        if not self.require():return
        rows=[[(v,i) for v in (datetime.fromtimestamp(ts).strftime('%d-%m %H:%M:%S'),kind,json.dumps(data,ensure_ascii=False))] for i,ts,kind,data in self.t.events()]
        self.show_table('Gebeurtenissenlogboek',['Tijd','Gebeurtenis','Gegevens'],rows)
    def backup(self):
        if not self.require():return
        path,_=QFileDialog.getSaveFileName(self,tr('Back-up maken'),str(Path.cwd()/f"{self.t.path.stem}-backup.arena"),tr('Arena Pairing (*.arena);;Alle bestanden (*)'))
        if path:self.run(lambda:self.t.backup(path))
    def restore(self):
        source,_=QFileDialog.getOpenFileName(self,tr('Back-up kiezen'),str(Path.cwd()),tr('Alle bestanden (*)'))
        if not source:return
        dest,_=QFileDialog.getSaveFileName(self,tr('Herstel naar nieuw bestand'),str(Path.cwd()/'hersteld.arena'),'Arena Pairing (*.arena)')
        if not dest:return
        try:self.install(Tournament.restore(source,dest))
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e:self.error(e)
    def closeEvent(self,event):
        self.clear_ready_name()
        if self.t:
            try:self.t.close()
            except (sqlite3.Error,OSError) as e:self.error(e); event.ignore(); return
            self.t=None
        self.closing=True; self.live_window.hide()
        self.update_action_availability()
        self.timer.stop(); self.layout_timer.stop(); self.result_menu.close(); self.away_status_menu.close()
        for t in (self.ready,self.live,self.away):t.shutdown()
        event.accept()

def create_application(argv):
    # XCB reads -name for the instance and applicationName for the class.
    # Keep the actual Python arguments and the explicit QSettings namespace.
    linux=sys.platform.startswith('linux')
    qt_argv=[argv[0], '-name', LINUX_INSTANCE, *argv[1:]] if linux else list(argv)
    app=QApplication(qt_argv)
    app.setApplicationName(LINUX_CLASS if linux else NAME)
    app.setApplicationDisplayName(NAME)
    if linux:app.setDesktopFileName(LINUX_INSTANCE)
    app.setApplicationVersion(VERSION); app.setWindowIcon(arena_icon())
    return app


def main():
    with quiet_qt_warnings():
        return run_application()


def run_application():
    app=create_application(sys.argv)
    smoke='--smoke-test' in sys.argv[1:]
    w=Window(None if smoke else QSettings('Arena','Arena')); w.show()
    if smoke:
        import tempfile
        temporary=tempfile.TemporaryDirectory()
        t=Tournament.create(Path(temporary.name)/'smoke.arena','Smoke test')
        if t.backup_warning or not t.backup_path.is_file():
            t.close(); w.close(); temporary.cleanup(); return 6
        a=t.add('White',3); b=t.add('Black',3)
        t.pair(a,b,manual=True)
        # Exercise weighted matching and the same atomic column write as the UI.
        from plans import plan_columns
        ids = [t.add(f'Ready {i}', 3) for i in range(4)]
        pairs = plan_columns(t.state().suggestions(t.clock(), limit=None))[0]
        if len(pairs) != 2 or {p for pair in pairs for p in pair} != set(ids):
            t.close(); w.close(); temporary.cleanup(); return 5
        t.pair_column(pairs, auto_board=True)
        # Exercise persisted rename without changing the report name expected by printer tests.
        t.rename('Smoke test renamed')
        if t.state().name!='Smoke test renamed':
            t.close(); w.close(); temporary.cleanup(); return 7
        t.rename('Smoke test')
        # Exercise automatic backup, manual backup and restore on Windows too.
        try:
            if t.backup_warning: raise OSError(t.backup_warning)
            with Tournament(t.backup_path,auto_backup=False,read_only=True) as saved:
                if saved.events()!=t.events(): raise OSError('Automatic backup differs')
            manual=t.backup(Path(temporary.name)/'manual.arena')
            with Tournament.restore(manual,Path(temporary.name)/'restored.arena',auto_backup=False) as restored:
                if restored.events()!=t.events(): raise OSError('Restored backup differs')
        except (ArenaError,sqlite3.Error,OSError,ValueError):
            t.close(); w.close(); temporary.cleanup(); return 6
        w.install(t)
        if w.windowIcon().isNull() or w.live.rowCount()!=3:
            w.close(); temporary.cleanup(); return 2
        w.update_preferences(Preferences('en',12,'ivory'))
        w.update_preferences(Preferences('en',12,'graphite'))
        about=w.make_about_dialog()
        if about.windowTitle()!=tr('Over Arena Pairing') or not any(SPONSORS_URL in label.text() for label in about.findChildren(QLabel)):
            about.close(); w.close(); temporary.cleanup(); return 4
        about.close(); about.deleteLater()
        try:
            report=build_report(t.state(),'live',t.clock())
            if export_pdf(report,Path(temporary.name)/'smoke.pdf')<1:raise OSError('PDF smoke test')
            # Explicit test-only native printer probe; normal GUI is unchanged.
            if '--smoke-native-print' in sys.argv[1:]:
                from PySide6.QtPrintSupport import QPrinterInfo, QPrinter
                from printing import make_printer, render_report
                name='ArenaCI'
                if name not in QPrinterInfo.availablePrinterNames():raise OSError('CI printer not detected')
                printer=make_printer(); printer.setPrinterName(name); printer.setDocName('Arena CI smoke')
                if not printer.isValid() or printer.outputFormat()!=QPrinter.OutputFormat.NativeFormat:raise OSError('Native printer unavailable')
                if render_report(report,printer)<1:raise OSError('Native print smoke test')
                print('Arena native print submitted',flush=True)
        except (OSError,ValueError,RuntimeError):
            w.close(); temporary.cleanup(); return 3
        QTimer.singleShot(100,w.close)
    elif len(sys.argv)>1:
        try:w.install(Tournament(sys.argv[1]))
        except (ArenaError,sqlite3.Error,OSError,ValueError) as e:w.error(e)
    code=app.exec()
    # Destroy the window and its native children while QApplication is alive.
    # No per-row menus or delayed callbacks survive the event loop.
    from shiboken6 import delete, isValid
    if isValid(w):delete(w)
    del w
    import gc
    gc.collect()
    if smoke:temporary.cleanup()
    return code
if __name__=='__main__':sys.exit(main())
