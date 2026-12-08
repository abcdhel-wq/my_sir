"""Service pembuatan dokumen PDF (Kwitansi Transaksi dan Laporan Penjualan) bergaya Swiss Minimalist."""
from datetime import datetime
from fpdf import FPDF


class _SwissPDF(FPDF):
    """Subclass FPDF dengan footer halaman bernomor otomatis."""

    def __init__(self, *args, doc_label: str = 'KASIR TOKO OOP', **kwargs):
        super().__init__(*args, **kwargs)
        self.doc_label = doc_label

    def footer(self):
        self.set_y(-13)
        self.set_draw_color(220, 220, 216)
        self.set_line_width(0.25)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(2)
        self.set_font('Helvetica', '', 7.5)
        self.set_text_color(120, 120, 116)
        self.cell(0, 5, PdfService._safe_text(self.doc_label), align='L')
        self.cell(0, 5, f'Halaman {self.page_no()}/{{nb}}', align='R')


class PdfService:
    """Menghasilkan byte PDF siap unduh untuk kwitansi dan laporan penjualan."""

    WARNA_HITAM = (17, 17, 17)
    WARNA_ABU = (95, 95, 92)
    WARNA_MUTED = (138, 138, 134)
    WARNA_GARIS = (222, 222, 218)
    WARNA_LATAR = (246, 246, 244)
    WARNA_MERAH = (225, 37, 27)
    WARNA_HIJAU = (13, 122, 78)

    @staticmethod
    def _safe_text(val) -> str:
        if val is None:
            return '-'
        return str(val).encode('latin-1', 'replace').decode('latin-1')

    @staticmethod
    def _format_rp(nominal) -> str:
        return f"Rp {int(nominal or 0):,}"

    @staticmethod
    def _format_tanggal(val) -> str:
        if isinstance(val, datetime):
            return val.strftime('%d/%m/%Y %H:%M')
        if val is None:
            return '-'
        teks = str(val)
        return teks[:16] if len(teks) >= 16 else teks

    @classmethod
    def _gambar_header(cls, pdf: FPDF, judul: str, subjudul: str, kode_dokumen: str):
        lebar_konten = pdf.w - pdf.l_margin - pdf.r_margin
        x0 = pdf.l_margin
        y0 = pdf.t_margin

        # Aksen garis Swiss vermilion di pojok kiri atas
        pdf.set_fill_color(*cls.WARNA_MERAH)
        pdf.rect(x0, y0, 18, 2.2, style='F')
        pdf.set_fill_color(*cls.WARNA_HITAM)
        pdf.rect(x0 + 18, y0, lebar_konten - 18, 0.7, style='F')

        pdf.set_y(y0 + 5)
        pdf.set_font('Helvetica', 'B', 8)
        pdf.set_text_color(*cls.WARNA_MUTED)
        pdf.cell(lebar_konten * 0.65, 4, 'KASIR TOKO OOP  /  SISTEM POS MINIMALIS', align='L')
        pdf.set_font('Helvetica', 'B', 8.5)
        pdf.set_text_color(*cls.WARNA_HITAM)
        pdf.cell(lebar_konten * 0.35, 4, cls._safe_text(kode_dokumen), align='R', new_x='LMARGIN', new_y='NEXT')

        pdf.ln(1)
        pdf.set_font('Helvetica', 'B', 18)
        pdf.set_text_color(*cls.WARNA_HITAM)
        pdf.cell(lebar_konten, 9, cls._safe_text(judul), new_x='LMARGIN', new_y='NEXT')

        pdf.set_font('Helvetica', '', 9.5)
        pdf.set_text_color(*cls.WARNA_ABU)
        pdf.cell(lebar_konten, 5, cls._safe_text(subjudul), new_x='LMARGIN', new_y='NEXT')

        pdf.ln(3)
        pdf.set_draw_color(*cls.WARNA_HITAM)
        pdf.set_line_width(0.45)
        pdf.line(x0, pdf.get_y(), x0 + lebar_konten, pdf.get_y())
        pdf.ln(5)

    def buat_kwitansi_pdf(self, jenis: str, data: dict, nama_petugas: str = '-') -> bytes:
        """Membuat PDF kwitansi/struk resmi untuk transaksi penjualan atau pembelian."""
        if jenis not in ('penjualan', 'pembelian'):
            raise ValueError('Jenis kwitansi tidak valid')

        is_penjualan = jenis == 'penjualan'
        kode_prefix = 'KW-JUAL' if is_penjualan else 'KW-BELI'
        kode_dok = f"{kode_prefix}-{int(data['id']):05d}"
        judul = 'KWITANSI PENJUALAN' if is_penjualan else 'KWITANSI PEMBELIAN'
        subjudul = 'Bukti Transaksi Resmi Pelanggan' if is_penjualan else 'Bukti Transaksi Pengadaan Supplier'
        label_pihak = 'PELANGGAN' if is_penjualan else 'SUPPLIER'

        pdf = _SwissPDF(orientation='P', unit='mm', format='A4', doc_label=f'{kode_dok}  |  Kasir Toko OOP')
        pdf.alias_nb_pages()
        pdf.set_margins(16, 14, 16)
        pdf.set_auto_page_break(auto=True, margin=18)
        pdf.add_page()

        self._gambar_header(pdf, judul, subjudul, kode_dok)

        lebar = pdf.w - pdf.l_margin - pdf.r_margin
        x0 = pdf.l_margin

        # Blok metadata 2 kolom bergaya Swiss grid
        y_meta = pdf.get_y()
        kol_kiri = lebar * 0.54
        kol_kanan = lebar * 0.46

        pdf.set_font('Helvetica', 'B', 7.5)
        pdf.set_text_color(*self.WARNA_MUTED)
        pdf.cell(kol_kiri, 4, label_pihak)
        pdf.cell(kol_kanan, 4, 'DETAIL TRANSAKSI', new_x='LMARGIN', new_y='NEXT')

        pdf.set_font('Helvetica', 'B', 11)
        pdf.set_text_color(*self.WARNA_HITAM)
        pdf.cell(kol_kiri, 6, self._safe_text(data.get('nama_orang')))
        pdf.set_font('Helvetica', '', 9.5)
        pdf.cell(kol_kanan, 6, f"Tanggal   : {self._format_tanggal(data.get('tanggal'))}", new_x='LMARGIN', new_y='NEXT')

        telepon = data.get('telepon_orang') or '-'
        alamat = data.get('alamat_orang') or '-'
        pdf.set_font('Helvetica', '', 9)
        pdf.set_text_color(*self.WARNA_ABU)
        pdf.cell(kol_kiri, 5, f"Telp: {self._safe_text(telepon)}")
        pdf.set_text_color(*self.WARNA_HITAM)
        pdf.cell(kol_kanan, 5, f"Petugas   : {self._safe_text(nama_petugas)}", new_x='LMARGIN', new_y='NEXT')

        pdf.set_text_color(*self.WARNA_ABU)
        pdf.cell(kol_kiri, 5, f"Alamat: {self._safe_text(alamat)[:48]}")
        pdf.set_font('Helvetica', 'B', 9)
        pdf.set_text_color(*self.WARNA_HIJAU)
        pdf.cell(kol_kanan, 5, 'Status    : LUNAS', new_x='LMARGIN', new_y='NEXT')

        pdf.ln(4)
        pdf.set_draw_color(*self.WARNA_GARIS)
        pdf.set_line_width(0.25)
        pdf.line(x0, pdf.get_y(), x0 + lebar, pdf.get_y())
        pdf.ln(6)

        # Tabel rincian barang
        col_w = [28, 72, 18, 29, 31]
        headers = ['KODE', 'NAMA BARANG', 'QTY', 'HARGA SATUAN', 'SUBTOTAL']
        aligns = ['L', 'L', 'R', 'R', 'R']

        pdf.set_fill_color(*self.WARNA_HITAM)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font('Helvetica', 'B', 8)
        for w, h, al in zip(col_w, headers, aligns):
            pdf.cell(w, 8, h, align=al, fill=True)
        pdf.ln()

        nama_item = self._safe_text(data.get('nama_barang'))
        merk = self._safe_text(data.get('merk') or '')
        deskripsi_item = f"{nama_item} ({merk})" if merk and merk != '-' else nama_item

        pdf.set_fill_color(*self.WARNA_LATAR)
        pdf.set_text_color(*self.WARNA_HITAM)
        pdf.set_font('Helvetica', '', 9.5)
        row_vals = [
            self._safe_text(data.get('kode_barang')),
            deskripsi_item[:38],
            str(int(data.get('jumlah', 0))),
            self._format_rp(data.get('harga_satuan')),
            self._format_rp(data.get('total')),
        ]
        for idx, (w, val, al) in enumerate(zip(col_w, row_vals, aligns)):
            if idx == 4:
                pdf.set_font('Helvetica', 'B', 9.5)
            pdf.cell(w, 10, val, align=al, fill=True)
        pdf.ln(14)

        # Blok ringkasan pembayaran di sisi kanan
        summary_x = x0 + lebar - 78
        for label, nominal, is_total in [
            ('TOTAL TAGIHAN', data.get('total'), True),
            ('DIBAYAR', data.get('bayar'), False),
            ('KEMBALIAN', data.get('kembalian'), False),
        ]:
            pdf.set_x(summary_x)
            if is_total:
                pdf.set_draw_color(*self.WARNA_HITAM)
                pdf.set_line_width(0.4)
                pdf.line(summary_x, pdf.get_y(), x0 + lebar, pdf.get_y())
                pdf.ln(1.5)
                pdf.set_x(summary_x)
                pdf.set_font('Helvetica', 'B', 10.5)
                pdf.set_text_color(*self.WARNA_HITAM)
            else:
                pdf.set_font('Helvetica', '', 9.5)
                pdf.set_text_color(*self.WARNA_ABU)
            pdf.cell(38, 7, label, align='L')
            pdf.set_text_color(*self.WARNA_HITAM)
            pdf.set_font('Helvetica', 'B' if is_total else '', 10.5 if is_total else 9.5)
            pdf.cell(40, 7, self._format_rp(nominal), align='R', new_x='LMARGIN', new_y='NEXT')

        pdf.ln(14)
        pdf.set_draw_color(*self.WARNA_GARIS)
        pdf.set_line_width(0.25)
        pdf.line(x0, pdf.get_y(), x0 + lebar, pdf.get_y())
        pdf.ln(4)

        pdf.set_font('Helvetica', '', 8.5)
        pdf.set_text_color(*self.WARNA_ABU)
        pdf.multi_cell(
            lebar,
            4.5,
            'Kwitansi ini dihasilkan secara otomatis oleh sistem Kasir Toko OOP dan sah sebagai bukti pembayaran resmi. '
            f'Dicetak pada {datetime.now().strftime("%d/%m/%Y %H:%M")}.',
        )

        return bytes(pdf.output())

    def buat_laporan_penjualan_pdf(self, laporan: dict, nama_petugas: str = '-') -> bytes:
        """Membuat PDF laporan penjualan (harian, bulanan, atau tahunan) berorientasi Landscape."""
        periode = laporan.get('periode', 'harian').upper()
        label_periode = laporan.get('label_periode', '-')
        kode_dok = f"LAP-JUAL-{periode[:3]}-{laporan.get('nilai_filter', '')}"

        pdf = _SwissPDF(orientation='L', unit='mm', format='A4', doc_label=f'Laporan Penjualan {periode.title()} ({label_periode})')
        pdf.alias_nb_pages()
        pdf.set_margins(14, 13, 14)
        pdf.set_auto_page_break(auto=True, margin=18)
        pdf.add_page()

        self._gambar_header(
            pdf,
            f'LAPORAN PENJUALAN {periode}',
            f'Periode: {label_periode}   |   Dicetak oleh: {nama_petugas}   |   Waktu cetak: {datetime.now().strftime("%d/%m/%Y %H:%M")}',
            kode_dok,
        )

        lebar = pdf.w - pdf.l_margin - pdf.r_margin
        x0 = pdf.l_margin

        # 4-card KPI strip bergaya Swiss grid
        kpis = [
            ('TOTAL TRANSAKSI', f"{int(laporan.get('jumlah_transaksi', 0)):,} trx"),
            ('TOTAL UNIT TERJUAL', f"{int(laporan.get('total_item', 0)):,} unit"),
            ('TOTAL OMZET PENJUALAN', self._format_rp(laporan.get('total_omzet', 0))),
            ('ESTIMASI LABA KOTOR', self._format_rp(laporan.get('estimasi_laba', 0))),
        ]
        kpi_w = lebar / 4
        y_kpi = pdf.get_y()
        for idx, (lbl, val) in enumerate(kpis):
            kx = x0 + idx * kpi_w
            pdf.set_draw_color(*self.WARNA_GARIS)
            pdf.set_fill_color(*self.WARNA_LATAR)
            pdf.rect(kx, y_kpi, kpi_w - 2, 16, style='DF')
            pdf.set_xy(kx + 3, y_kpi + 2.5)
            pdf.set_font('Helvetica', 'B', 7)
            pdf.set_text_color(*self.WARNA_MUTED)
            pdf.cell(kpi_w - 8, 4, lbl)
            pdf.set_xy(kx + 3, y_kpi + 7.5)
            pdf.set_font('Helvetica', 'B', 11.5)
            pdf.set_text_color(*(self.WARNA_HIJAU if idx == 3 else self.WARNA_HITAM))
            pdf.cell(kpi_w - 8, 6, val)

        pdf.set_y(y_kpi + 21)

        # Tabel transaksi penjualan
        col_w = [14, 34, 24, 64, 46, 16, 25, 24, 22]  # total = 269 mm (A4 landscape content width)
        headers = ['ID', 'TANGGAL', 'KODE', 'NAMA BARANG', 'PELANGGAN', 'QTY', 'HARGA', 'TOTAL', 'LABA']
        aligns = ['L', 'L', 'L', 'L', 'L', 'R', 'R', 'R', 'R']

        def cetak_header_tabel():
            pdf.set_fill_color(*self.WARNA_HITAM)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font('Helvetica', 'B', 7.5)
            for w, h, al in zip(col_w, headers, aligns):
                pdf.cell(w, 8, h, align=al, fill=True)
            pdf.ln()

        cetak_header_tabel()

        rows = laporan.get('rows', [])
        if not rows:
            pdf.set_fill_color(*self.WARNA_LATAR)
            pdf.set_text_color(*self.WARNA_ABU)
            pdf.set_font('Helvetica', 'I', 9.5)
            pdf.cell(sum(col_w), 12, 'Tidak ada transaksi penjualan pada periode ini.', align='C', fill=True)
            pdf.ln()
        else:
            for idx, r in enumerate(rows):
                if pdf.get_y() > pdf.h - 28:
                    pdf.add_page()
                    cetak_header_tabel()

                is_zebra = idx % 2 == 1
                pdf.set_fill_color(*(self.WARNA_LATAR if is_zebra else (255, 255, 255)))
                pdf.set_text_color(*self.WARNA_HITAM)
                pdf.set_font('Helvetica', '', 8.5)
                vals = [
                    f"#{int(r['id'])}",
                    self._format_tanggal(r['tanggal']),
                    self._safe_text(r['kode_barang'])[:12],
                    self._safe_text(r['nama_barang'])[:34],
                    self._safe_text(r['nama_pelanggan'])[:24],
                    str(int(r['jumlah'])),
                    self._format_rp(r['harga_satuan']),
                    self._format_rp(r['total']),
                    self._format_rp(r['laba']),
                ]
                for c_idx, (w, val, al) in enumerate(zip(col_w, vals, aligns)):
                    if c_idx == 7:
                        pdf.set_font('Helvetica', 'B', 8.5)
                    elif c_idx == 8:
                        pdf.set_font('Helvetica', '', 8.5)
                    pdf.cell(w, 7.5, val, align=al, fill=True)
                pdf.ln()

            # Baris Grand Total
            pdf.set_draw_color(*self.WARNA_HITAM)
            pdf.set_line_width(0.45)
            pdf.line(x0, pdf.get_y(), x0 + sum(col_w), pdf.get_y())
            pdf.set_font('Helvetica', 'B', 9)
            pdf.set_text_color(*self.WARNA_HITAM)
            pdf.set_fill_color(*self.WARNA_LATAR)
            pdf.cell(sum(col_w[:5]), 9, 'GRAND TOTAL', align='R', fill=True)
            pdf.cell(col_w[5], 9, f"{int(laporan.get('total_item', 0)):,}", align='R', fill=True)
            pdf.cell(col_w[6], 9, '', align='R', fill=True)
            pdf.cell(col_w[7], 9, self._format_rp(laporan.get('total_omzet', 0)), align='R', fill=True)
            pdf.set_text_color(*self.WARNA_HIJAU)
            pdf.cell(col_w[8], 9, self._format_rp(laporan.get('estimasi_laba', 0)), align='R', fill=True)
            pdf.ln()

        return bytes(pdf.output())
