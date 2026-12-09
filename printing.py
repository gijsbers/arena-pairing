"""Qt PrintSupport: one paginated renderer for preview, printers and PDF."""
from html import escape
from pathlib import Path
import os, tempfile, math
from PySide6.QtCore import Qt, QRectF, QSizeF, QMarginsF, Signal
from PySide6.QtGui import QFont, QColor, QPainter, QPageSize, QPageLayout, QTextDocument, QTextOption, QTextCursor, QFontMetricsF
from PySide6.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewWidget
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog
from i18n import tr
from product import NAME
from reports import ReportBatch, pdf_filename
from dialogs import SilentMessage


def make_printer(pdf=None):
    printer=QPrinter(QPrinter.PrinterMode.HighResolution)
    if pdf is not None:
        printer.setOutputFileName(str(pdf))
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4),QPageLayout.Orientation.Portrait,QMarginsF(15,15,15,15),QPageLayout.Unit.Millimeter))
    printer.setFullPage(False)
    return printer


def text(value):
    return escape(str(value)).replace('\n','<br>')


def report_widths(report, width):
    """Fit short history columns to actual translated text; share the rest between names."""
    if not report.flex_columns or width is None:return report.widths
    font=QFont('Arial'); font.setPixelSize(14)
    normal=QFontMetricsF(font); font.setBold(True); bold=QFontMetricsF(font)
    flexible=set(report.flex_columns); widths=[0]*len(report.headers)
    for i,header in enumerate(report.headers):
        if i in flexible:continue
        measured=max([bold.horizontalAdvance(header)]+[normal.horizontalAdvance(row[i]) for row in report.rows])
        # Allow for both cell paddings, borders and rounding in Qt's table layout.
        widths[i]=max(1,math.ceil(100*(measured+20)/width))
    remaining=100-sum(widths)
    # On unusually narrow paper, allow wrapping rather than overflow the page.
    if remaining<15*len(flexible):return report.widths
    each,extra=divmod(remaining,len(flexible))
    for n,i in enumerate(sorted(flexible)):widths[i]=each+(n<extra)
    return tuple(widths)


def report_html(report,width=None):
    """All data escaped; no theme colours, internal values or remote content."""
    header_alignment='center' if report.centre_headers else 'left'
    headers=''.join(f'<th width="{w}%" bgcolor="#e9e9e9" align="{header_alignment}" style="color:#000000;">{text(h)}</th>' for h,w in zip(report.headers,report_widths(report,width)))
    def cell(col,value):
        alignment='center' if col in report.centred_columns else 'left'
        return f'<td align="{alignment}" valign="top" style="color:#000000;">{text(value) or "&nbsp;"}</td>'
    rows=''.join('<tr>'+''.join(cell(col,v) for col,v in enumerate(row))+'</tr>' for row in report.rows)
    if not rows:rows=f'<tr><td colspan="{len(report.headers)}">{text(report.empty_label)}</td></tr>'
    return '<html><body style="color:#000000;font-size:14px;"><table width="100%" border="0.5" cellspacing="0" cellpadding="5"><thead><tr>'+headers+'</tr></thead><tbody>'+rows+'</tbody></table></body></html>'


def document(html, width, height=None):
    doc=QTextDocument(); font=QFont('Arial'); font.setPixelSize(14)
    doc.setDefaultFont(font); doc.setDocumentMargin(0)
    option=doc.defaultTextOption(); option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere); doc.setDefaultTextOption(option)
    doc.setHtml(html)
    if height is None:doc.setTextWidth(width)
    else:
        doc.setPageSize(QSizeF(width,height))
        # Explicit header row count in addition to the HTML thead.
        cursor=QTextCursor(doc); cursor.movePosition(QTextCursor.MoveOperation.NextBlock)
        table=cursor.currentTable()
        if table is not None:
            fmt=table.format(); fmt.setHeaderRowCount(1); table.setFormat(fmt)
    return doc


def prepare_report(report,width,height):
    header_html=('<html><body style="color:#000000;font-size:14px;">'
                 f'<div style="font-size:22px;font-weight:bold;">{text(report.tournament)}</div>'
                 f'<div style="font-size:17px;font-weight:bold;">{text(report.title)}</div>'
                 f'<div>{text(report.timestamp)}</div>' + ''.join(f'<div>{text(s)}</div>' for s in report.summary)+'</body></html>')
    header=document(header_html,width)
    header_height=header.size().height()+12
    body_height=height-header_height-30
    if width<240 or body_height<100:raise OSError(tr('Papierformaat te klein voor dit overzicht.'))
    body=document(report_html(report,width),width,body_height)
    return header,body,header_height,body_height,max(1,body.pageCount())


def render_report(report, printer):
    """One print job; every report starts a fresh page, with global pagination."""
    rect=printer.pageRect(QPrinter.Unit.DevicePixel)
    sx=printer.logicalDpiX()/96; sy=printer.logicalDpiY()/96
    width=rect.width()/sx; height=rect.height()/sy
    reports=report.reports if isinstance(report,ReportBatch) else (report,)
    sections=[prepare_report(r,width,height) for r in reports]
    all_pages=[(section,local_page) for section in sections for local_page in range(1,section[-1]+1)]
    total=len(all_pages)
    first=max(1,printer.fromPage() or 1); last=min(total,printer.toPage() or total)
    pages=list(range(first,last+1))
    if not pages:raise OSError(tr('Geen gegevens.'))
    if printer.pageOrder()==QPrinter.PageOrder.LastPageFirst:pages.reverse()
    painter=QPainter()
    if not painter.begin(printer):raise OSError(tr('Afdrukken mislukt.'))
    try:
        for index,page in enumerate(pages):
            if index and not printer.newPage():raise OSError(tr('Afdrukken mislukt.'))
            (header,body,header_height,body_height,_),local_page=all_pages[page-1]
            painter.save(); painter.scale(sx,sy)
            painter.fillRect(QRectF(0,0,width,height),QColor('white'))
            header.drawContents(painter,QRectF(0,0,width,header_height))
            painter.save(); painter.setClipRect(QRectF(0,header_height,width,body_height))
            offset=(local_page-1)*body_height
            painter.translate(0,header_height-offset)
            body.drawContents(painter,QRectF(0,offset,width,body_height))
            painter.restore()
            font=QFont('Arial'); font.setPixelSize(12); painter.setFont(font); painter.setPen(QColor('black'))
            painter.drawText(QRectF(0,height-24,width,24),(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter).value,report.page_label.format(page=page,total=total))
            painter.restore()
    finally:
        ended=painter.end()
    if not ended or printer.printerState() in (QPrinter.PrinterState.Error,QPrinter.PrinterState.Aborted):raise OSError(tr('Afdrukken mislukt.'))
    return total


def export_pdf(report, destination):
    """Only replace the requested file after a successful PDF generation."""
    path=Path(destination)
    fd,temporary=tempfile.mkstemp(prefix='.arena-print-',suffix='.pdf',dir=path.parent); os.close(fd)
    try:
        printer=make_printer(temporary); pages=render_report(report,printer)
        del printer
        with open(temporary,'rb') as f:
            if f.read(5)!=b'%PDF-':raise OSError(tr('PDF opslaan mislukt.'))
        os.replace(temporary,path)
        return pages
    finally:
        if os.path.exists(temporary):os.unlink(temporary)


class ReportPreview(QPrintPreviewWidget):
    """Explicit navigation notification in addition to Qt's previewChanged.

    Qt does not guarantee a previewChanged notification for setCurrentPage.
    Read the actual current page after the native operation, never infer it
    from the requested page number.
    """
    pageNavigated=Signal()

    def setCurrentPage(self,page):
        QPrintPreviewWidget.setCurrentPage(self,page)
        self.pageNavigated.emit()


class ReportDialog(QDialog):
    def __init__(self,parent,report):
        super().__init__(parent); self.report=report; self.setWindowTitle(tr('Afdrukvoorbeeld')+' — '+report.title); self.resize(850,700)
        root=QVBoxLayout(self); bar=QHBoxLayout(); root.addLayout(bar)
        # A PDF-mode printer also permits a preview when no physical printer exists.
        self.printer=make_printer(''); self.preview=ReportPreview(self.printer,self)
        self.preview.paintRequested.connect(self.paint_preview)
        self.page=QLabel()
        def add(caption,fn):
            b=QPushButton(tr(caption)); b.clicked.connect(fn); bar.addWidget(b); return b
        self.previous_button=add('Vorige pagina',lambda:self.preview.setCurrentPage(max(1,self.preview.currentPage()-1)))
        self.next_button=add('Volgende pagina',lambda:self.preview.setCurrentPage(min(self.preview.pageCount(),self.preview.currentPage()+1)))
        bar.addWidget(self.page); bar.addStretch(1)
        add('−',lambda:self.preview.zoomOut()); add('+',lambda:self.preview.zoomIn())
        add('Hele pagina',self.preview.fitInView)
        root.addWidget(self.preview,1)
        self.message=QLabel(); self.message.setWordWrap(True); root.addWidget(self.message); self.message.hide()
        bar=QHBoxLayout(); root.addLayout(bar); bar.addStretch(1)
        self.print_button=add('Afdrukken…',self.print_report)
        self.pdf_button=add('PDF opslaan…',self.save_pdf)
        add('Sluiten',self.reject)
        self.preview.previewChanged.connect(self.update_page)
        self.preview.pageNavigated.connect(self.update_page)
        self.preview.updatePreview()
        self.update_page()

    def paint_preview(self,printer):
        try:render_report(self.report,printer)
        except (OSError,ValueError,RuntimeError) as e:
            self.message.setText(str(e)); self.message.show()
        else:self.message.hide()

    def update_page(self):
        page=self.preview.currentPage(); total=self.preview.pageCount()
        self.page.setText(self.report.page_label.format(page=page,total=total))
        self.previous_button.setEnabled(total>0 and page>1)
        self.next_button.setEnabled(total>0 and page<total)

    def print_report(self):
        printer=make_printer(); dialog=QPrintDialog(printer,self)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        try:render_report(self.report,printer)
        except (OSError,ValueError,RuntimeError) as e:SilentMessage.warning(self,NAME,str(e))

    def save_pdf(self):
        path,_=QFileDialog.getSaveFileName(self,tr('PDF opslaan…'),str(Path.cwd()/pdf_filename(self.report)),tr('PDF-bestand (*.pdf)'))
        if not path:return
        if not path.lower().endswith('.pdf'):
            path+='.pdf'
            if Path(path).exists() and not SilentMessage.question(self,NAME,tr('Bestaand PDF-bestand overschrijven?')):return
        try:export_pdf(self.report,path)
        except (OSError,ValueError,RuntimeError) as e:SilentMessage.warning(self,NAME,str(e))
