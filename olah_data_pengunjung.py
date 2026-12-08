import csv
from pathlib import Path
from datetime import datetime
from collections import Counter

KOLOM_WAJIB = [
    "id_pengunjung", "tanggal_kunjungan", "jam_masuk",
    "nama_pengunjung", "usia", "jenis_kelamin", "asal_kota",
    "tujuan_kunjungan", "durasi_kunjungan_menit",
    "pengeluaran_rp", "metode_pembayaran",
]

def baca_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV tidak memiliki header.")
        hilang = [k for k in KOLOM_WAJIB if k not in reader.fieldnames]
        if hilang:
            raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(hilang)}")
        return list(reader)

def samarkan_nama(nama):
    bagian = (nama or "").strip().split()
    return " ".join(kata[0] + "***" for kata in bagian) if bagian else "-"

def bersihkan_data(rows):
    seen, bersih, catatan = set(), [], []
    duplikat = 0
    ditolak = 0
    for nomor, row in enumerate(rows, start=2):
        row = {k: (v.strip() if isinstance(v, str) else "") for k, v in row.items()}
        identitas = row.get("id_pengunjung", "")
        if not identitas:
            ditolak += 1
            catatan.append(f"Baris {nomor}: ID pengunjung kosong.")
            continue
        if identitas in seen:
            duplikat += 1
            catatan.append(f"Baris {nomor}: duplikat ID {identitas} dihapus.")
            continue
        try:
            datetime.strptime(row["tanggal_kunjungan"], "%Y-%m-%d")
            datetime.strptime(row["jam_masuk"], "%H:%M")
            usia = int(row["usia"])
            durasi = int(row["durasi_kunjungan_menit"])
            pengeluaran = int(row["pengeluaran_rp"])
            if not 1 <= usia <= 100:
                raise ValueError("usia harus 1-100 tahun")
            if durasi <= 0:
                raise ValueError("durasi harus lebih dari 0")
            if pengeluaran < 0:
                raise ValueError("pengeluaran tidak boleh negatif")
            for k in ["nama_pengunjung", "jenis_kelamin", "asal_kota",
                      "tujuan_kunjungan", "metode_pembayaran"]:
                if not row.get(k):
                    raise ValueError(f"kolom {k} kosong")
        except ValueError as err:
            ditolak += 1
            catatan.append(f"Baris {nomor}: data tidak valid ({err}).")
            continue
        seen.add(identitas)
        bersih.append(row)
    return bersih, duplikat, ditolak, catatan

def buat_laporan(data, jumlah_awal, duplikat, ditolak, path):
    fields = [
        "jenis_baris", "id_pengunjung", "nama_masked", "tanggal_kunjungan",
        "jam_masuk", "usia", "jenis_kelamin", "asal_kota",
        "tujuan_kunjungan", "durasi_kunjungan_menit", "pengeluaran_rp",
        "metode_pembayaran", "indikator", "nilai", "keterangan",
    ]
    hasil = []
    for r in data:
        hasil.append({
            "jenis_baris": "data",
            "id_pengunjung": r["id_pengunjung"],
            "nama_masked": samarkan_nama(r["nama_pengunjung"]),
            "tanggal_kunjungan": r["tanggal_kunjungan"],
            "jam_masuk": r["jam_masuk"],
            "usia": r["usia"],
            "jenis_kelamin": r["jenis_kelamin"],
            "asal_kota": r["asal_kota"],
            "tujuan_kunjungan": r["tujuan_kunjungan"],
            "durasi_kunjungan_menit": r["durasi_kunjungan_menit"],
            "pengeluaran_rp": r["pengeluaran_rp"],
            "metode_pembayaran": r["metode_pembayaran"],
        })

    total = sum(int(r["pengeluaran_rp"]) for r in data)
    rata_usia = round(sum(int(r["usia"]) for r in data) / len(data), 1) if data else 0
    rata_durasi = round(sum(int(r["durasi_kunjungan_menit"]) for r in data) / len(data), 1) if data else 0
    ringkasan = [
        ("Jumlah data awal", jumlah_awal, "Jumlah baris dari CSV sumber."),
        ("Jumlah duplikat dihapus", duplikat, "Duplikasi berdasarkan ID pengunjung."),
        ("Jumlah data ditolak", ditolak, "Data yang tidak lolos validasi."),
        ("Jumlah pengunjung unik", len(data), "Jumlah data setelah pembersihan."),
        ("Rata-rata usia", rata_usia, "Satuan: tahun."),
        ("Rata-rata durasi kunjungan", rata_durasi, "Satuan: menit."),
        ("Total pengeluaran simulasi", total, "Satuan: rupiah; data simulasi."),
    ]

    for label, counter in [
        ("Asal kota", Counter(r["asal_kota"] for r in data)),
        ("Tujuan kunjungan", Counter(r["tujuan_kunjungan"] for r in data)),
        ("Jenis kelamin", Counter(r["jenis_kelamin"] for r in data)),
        ("Metode pembayaran", Counter(r["metode_pembayaran"] for r in data)),
    ]:
        for nama, jumlah in counter.most_common():
            ringkasan.append((f"{label}: {nama}", jumlah, f"Jumlah pengunjung berdasarkan {label.lower()}."))

    for indikator, nilai, keterangan in ringkasan:
        hasil.append({
            "jenis_baris": "ringkasan",
            "indikator": indikator,
            "nilai": nilai,
            "keterangan": keterangan,
        })

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(hasil)

def tampilkan(data, jumlah_awal, duplikat, ditolak):
    print("PENGOLAHAN DATA PENGUNJUNG TUNJUNGAN PLAZA SURABAYA")
    print("Jenis data: SIMULASI / BUKAN DATA RESMI PENGELOLA MALL")
    print("Periode contoh: 1-7 Desember 2026\n")
    headers = ["ID", "Nama (masking)", "Usia", "Asal", "Tujuan", "Durasi", "Pengeluaran"]
    print(f"{headers[0]:<10}{headers[1]:<20}{headers[2]:<7}{headers[3]:<13}"
          f"{headers[4]:<21}{headers[5]:<10}{headers[6]:<16}")
    print("-" * 97)
    for r in data:
        print(f"{r['id_pengunjung']:<10}{samarkan_nama(r['nama_pengunjung']):<20}"
              f"{r['usia']:<7}{r['asal_kota']:<13}{r['tujuan_kunjungan']:<21}"
              f"{r['durasi_kunjungan_menit']:<10}{'Rp' + format(int(r['pengeluaran_rp']), ',').replace(',', '.'):<16}")
    total = sum(int(r["pengeluaran_rp"]) for r in data)
    rata_usia = sum(int(r["usia"]) for r in data) / len(data) if data else 0
    rata_durasi = sum(int(r["durasi_kunjungan_menit"]) for r in data) / len(data) if data else 0
    print("\nRINGKASAN PENGOLAHAN DATA")
    print(f"Jumlah baris data awal       : {jumlah_awal}")
    print(f"Jumlah duplikat dihapus     : {duplikat}")
    print(f"Jumlah data ditolak         : {ditolak}")
    print(f"Jumlah pengunjung unik      : {len(data)}")
    print(f"Rata-rata usia              : {rata_usia:.1f} tahun")
    print(f"Rata-rata durasi kunjungan  : {rata_durasi:.1f} menit")
    print(f"Total pengeluaran simulasi : Rp{total:,}".replace(",", "."))
    for judul, counter in [
        ("JUMLAH PENGUNJUNG BERDASARKAN ASAL KOTA", Counter(r["asal_kota"] for r in data)),
        ("JUMLAH PENGUNJUNG BERDASARKAN TUJUAN", Counter(r["tujuan_kunjungan"] for r in data)),
        ("JENIS KELAMIN", Counter(r["jenis_kelamin"] for r in data)),
        ("METODE PEMBAYARAN", Counter(r["metode_pembayaran"] for r in data)),
    ]:
        print(f"\n{judul}")
        for nama, jumlah in counter.most_common():
            print(f"- {nama:<20}: {jumlah}")

def main():
    folder = Path(__file__).resolve().parent
    try:
        raw = baca_csv(folder / "data_pengunjung_tunjungan_plaza.csv")
        data, duplikat, ditolak, catatan = bersihkan_data(raw)
        tampilkan(data, len(raw), duplikat, ditolak)
        output = folder / "laporan_pengunjung_tunjungan_plaza.csv"
        buat_laporan(data, len(raw), duplikat, ditolak, output)
        print(f"\nFile hasil pengolahan berhasil dibuat: {output.name}")
        if catatan:
            print("\nCATATAN VALIDASI")
            for item in catatan:
                print("-", item)
    except (FileNotFoundError, PermissionError, ValueError, csv.Error) as err:
        print(f"[ERROR] {err}")

if __name__ == "__main__":
    main()
