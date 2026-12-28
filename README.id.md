# AnywhereMCP

[![Checks](https://github.com/farrashaykar/AnywhereMCP/actions/workflows/checks.yml/badge.svg)](https://github.com/farrashaykar/AnywhereMCP/actions/workflows/checks.yml)
[![Release](https://img.shields.io/github/v/release/farrashaykar/AnywhereMCP)](https://github.com/farrashaykar/AnywhereMCP/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Rust](https://img.shields.io/badge/rust-stable-orange?logo=rust)](https://www.rust-lang.org/)

[English](README.md) | **Bahasa Indonesia**

**Kode dari mana saja. Tetap pegang kendali.**

Jalankan gateway Rust di mesin yang menyimpan checkout Anda: desktop, server
pengembangan, atau VPS. Hubungkan asisten berbasis web yang mendukung server
MCP kustom dan token Bearer, atau pakai klien stdio lokal. Asisten tidak butuh
aplikasi pendamping. Anda mengatur gateway dari konsol browser lokal atau CLI.

Beri reviewer akses ke ringkasan Git, biarkan agen pemrograman meminta
perubahan, dan tinggalkan handoff untuk sesi besok. Setiap klien mendapat
token sendiri.

![Meninjau permintaan agen di konsol lokal](docs/overview.png)

## Isi utama

- **Akses terbatas per token.** Setiap klien mendapat token Bearer sendiri
  dengan masa berlaku dan cakupan akses. Aturan tool, batas bersama, dan batas
  konkurensi ditegakkan oleh gateway. Job eksekusi mulai dalam keadaan
  ditolak sampai pemilik mendaftarkan perintah tetap dan mengubah aturannya.
  Lihat [Akses dan persetujuan](docs/access.md).
- **Persetujuan dari konsol atau ponsel.** Permintaan dengan aturan Ask
  menunggu keputusan manusia di konsol atau CLI, atau lewat Telegram,
  WhatsApp Business, webhook bertanda tangan, atau ntfy. Agen tidak bisa
  menyetujui permintaannya sendiri. Lihat
  [Kanal persetujuan](docs/approvals.md).
- **Memori antar sesi.** Catatan dan handoff disimpan di database SQLite
  privat workspace, dengan pencarian kata kunci, semantik, atau hibrida dan
  model lokal opsional. Chat tetap di tab browser Anda. Lihat
  [Model dan memori](docs/models.md).
- **Job dan integrasi.** Jadwalkan job dengan argumen tetap, buka tampilan
  SQLite atau repositori lewat konektor native, tambah adapter dengan Rust
  SDK, atau aktifkan desktop virtual Linux opsional. Lihat
  [Job dan alur kerja](docs/workflows.md) dan
  [Konektor dan integrasi](docs/integrations.md).

## Kenapa proyek ini ada

Desainnya berangkat dari model ancaman saat asisten jarak jauh tidak punya
shell langsung di mesin Anda. [Audit repositori](docs/AUDIT.md) mencatat
inventaris fitur, celah, dan perbaikan yang sudah masuk sejak baseline.
[Arsitektur](docs/ARCHITECTURE.md) menjelaskan batas kepercayaan dan alur
data, dan [Keamanan](SECURITY.md) mencantumkan hal yang ditegakkan saat ini.

[Analisis pesaing](docs/COMPETITOR-ANALYSIS.md) membandingkan AnywhereMCP
dengan Obot, Docker MCP Gateway, IBM ContextForge, Bifrost, dan Composio
berdasarkan sumber resmi. [Evaluasi](docs/EVALUATION.md) menerbitkan angka
terukur yang terikat ke commit dan run CI, dengan JSON mentah di
`docs/evaluation/`. Angka yang lemah tetap ada di tabel; perbaikannya masuk
ke produk atau tes.

## Instalasi

### Linux x86-64

Pasang rilis terbaru dengan verifikasi checksum:

```sh
curl -fsSL https://raw.githubusercontent.com/farrashaykar/AnywhereMCP/main/packaging/install-web.sh | sh
```

Skrip mengunduh bundel rilis, memverifikasi SHA-256 terhadap manifes rilis,
dan memasang `anywheremcp` ke `~/.local/bin`. Tambahkan direktori itu ke
`PATH` jika belum ada. Bundel offline butuh glibc 2.39 atau lebih baru.
Konsol dan asetnya sudah tertanam di executable. Rollback dan setup systemd
ada di [Instalasi Linux](docs/linux.md).

Anda juga bisa mengunduh bundel dari
[Releases](https://github.com/farrashaykar/AnywhereMCP/releases/latest),
memverifikasi manifes bertanda tangan dengan langkah di
[Instalasi Linux](docs/linux.md), lalu menjalankan `./install.sh` dari bundel
yang sudah diekstrak.

### Windows, macOS, dan Linux ARM64

Halaman rilis `v1.0.0` membawa bundel Linux x86-64 dan arsip sumber. Build
dari sumber di bawah untuk platform lain. Workflow Checks membangun dan
menguji sumber di Windows, macOS (Apple Silicon dan Intel), serta Linux
ARM64; lihat [kompatibilitas](docs/COMPATIBILITY.md) untuk matriksnya.
Workflow rilis mendefinisikan aset untuk target tersebut pada tag
berikutnya. [Opsi deployment](docs/DEPLOYMENT.md) mencakup setiap jalur per
platform.

### Build dari sumber

Pakai Rust stable terbaru dengan Cargo, compiler C untuk SQLite bawaan, dan
Node.js 24 dengan npm. Build dasbor terlebih dahulu. Cargo menanam aset itu
ke executable, jadi menjalankan gateway tidak butuh proses Node.js.

```sh
npm ci --prefix web
npm run build --prefix web
cargo build --locked --release
```

Binary ada di `target/release/anywheremcp` (atau `anywheremcp.exe` di
Windows). Perintah pemeriksaan lokal ada di [CONTRIBUTING.md](CONTRIBUTING.md).

## Mulai cepat

Perintah ini mengasumsikan instalasi Linux x86-64 dan shell POSIX. Pakai
direktori baru untuk percobaan.

```sh
mkdir -p "$HOME/anywheremcp-trial"
echo 'Hello from the workspace' > "$HOME/anywheremcp-trial/hello.txt"
anywheremcp init "$HOME/anywheremcp-trial"
anywheremcp start
```

`start` mencetak URL konsol (`http://127.0.0.1:8932/`) dan membukanya jika
ada terminal yang terpasang. Di terminal kedua, cetak kunci pemilik:

```sh
anywheremcp admin-key
```

1. Masuk ke konsol dengan kunci itu. Kunci yang sama adalah satu baris di
   `admin.key` dalam direktori state bawaan `~/.anywheremcp`.
2. Buka **Connections** dan tambah agen. Biarkan bawaan read-only, 60 menit
   untuk tes ini. Salin token agen baru selama masih terlihat.
3. Di klien yang mendukung Streamable HTTP dan kredensial Bearer, isi
   endpoint `http://127.0.0.1:8931/mcp` dan pakai token agen di header
   `Authorization`. Jangan taruh kunci pemilik di pengaturan klien.
4. Minta klien memanggil `read_file` dengan `{"path":"hello.txt"}`. Tinjau
   permintaan di **Approvals** dan pilih **Approve once**.
5. Minta agen yang sama memanggil `approval_resume` dengan ID permintaan yang
   dikembalikan. Hasilnya berisi teks file dan revisi SHA-256.
6. Cabut token di **Connections** dan hentikan gateway dengan Ctrl+C.

Untuk klien stdio lokal, jalankan binary yang sama dengan argumen `stdio`,
`AMCP_HOME` yang sama, dan token agen di `AMCP_TOKEN`. Daemon harus sudah
berjalan. Pakai `start --no-dashboard` untuk mengatur gateway lewat CLI tanpa
menyajikan konsol.

## Cara pakai

### Konsol

Konsol lokal di `http://127.0.0.1:8932/` mencakup Connections, Approvals,
Policies, Memory, Chat, Workflows, Models, Activity, dan Settings.
**Pause access** memblokir panggilan baru dan menghapus persetujuan.
**kill switch** mencabut semua token, membatalkan job terkelola, menghentikan
desktop virtual, dan menonaktifkan jadwal, kanal, serta konektor native.
Kuncinya bertahan setelah restart. Langkah pemulihan ada di
[Akses dan persetujuan](docs/access.md#emergency-stop).

### CLI

Jalankan `anywheremcp --help` untuk perintah yang dikelompokkan: Setup,
Daily, Access, dan Advanced. Perintah umum:

```sh
anywheremcp status
anywheremcp approvals
anywheremcp approve <request-id>
anywheremcp issue reviewer --read-only --minutes 15
anywheremcp revoke <agent-id>
```

`issue` membuat token dengan cakupan yang diminta. `--no-lease` menghapus
masa berlaku; pakai hanya jika Anda mengelola pencabutan sendiri.

### Hubungkan klien

| Klien | Endpoint | Kredensial |
| --- | --- | --- |
| Klien stdio lokal | `anywheremcp stdio` | `AMCP_TOKEN` |
| Klien Streamable HTTP lokal | `http://127.0.0.1:8931/mcp` | Token agen Bearer |
| Klien HTTP jarak jauh | Hostname HTTPS Anda ditambah `/mcp` | Token agen Bearer |
| Pemilik | `http://127.0.0.1:8932/` atau CLI | Kunci pemilik |

Kedua listener terikat ke loopback secara bawaan. Klien jarak jauh mencapai
listener MCP lewat tunnel yang Anda kendalikan. API pemilik tetap lokal.
Lihat [Hubungkan klien](docs/access.md) untuk pendaftaran tunnel, rute
OAuth, dan cakupan token, serta [Deployment](docs/DEPLOYMENT.md) untuk setup
VPS.

### Persetujuan di luar meja

Buka **Approvals** untuk menghubungkan
[Telegram atau WhatsApp Business](docs/approvals.md). Kanal mulai dalam
keadaan nonaktif. Webhook bertanda tangan dan ntfy juga tersedia. Keputusan
pertama menang di konsol, CLI, dan kanal.

![Pengaturan persetujuan di konsol lokal](docs/approval-channels.png)

### Lainnya

| Tugas | Mulai di sini |
| --- | --- |
| Tinjau perubahan | Pilih **Compare versions** pada permintaan tulis. Aktifkan pemulihan file di **Activity** sebelum perubahan jika Anda butuh rollback. |
| Serahkan pekerjaan ke agen lain | Simpan handoff di **Memory**. Biarkan klien berikutnya memanggil `handoff_read`. |
| Cari catatan berdasarkan makna | [Pilih model embedding](docs/models.md) lalu pakai pencarian semantik atau hibrida. |
| Chat dengan model lokal | Pilih model chat dan aktifkan memori atau saran tool per percakapan. |
| Jalankan build berulang | [Daftarkan job](docs/workflows.md), atur urutannya, lalu pilih run manual atau interval. |
| Baca tampilan laporan | [Aktifkan konektor](docs/integrations.md) untuk tampilan SQLite atau repositori. |
| Kendalikan aplikasi uji | Jalankan [desktop virtual](docs/desktop.md) dan ambil kendali saat perlu. |
| Perluas gateway | Pakai [Rust SDK](sdk/README.md) atau adapter tetap. |

## Batas dan deployment

Build ini melayani satu pemilik dan satu checkout tepercaya. Gateway menerima
permintaan POST Streamable HTTP di loopback dan mendukung proxy HTTPS
terpisah yang dikelola operator. Biarkan konsol di loopback. Proyek ini tidak
mengoperasikan relay publik. Lihat [Opsi deployment](docs/DEPLOYMENT.md).

Bawaan bersama: 8 agen bersamaan, 8 panggilan bersamaan, dan 8 permintaan
HTTP berjalan. Body di atas 256 KiB ditolak dengan 413. Daftar direktori
mengembalikan paling banyak 500 entri. Pembacaan teks berhenti di 128 KiB.
Memori bersama menampung sampai 10.000 catatan dan aktivitas menyimpan 1.000
event terbaru. [Reliability](docs/RELIABILITY.md) mencantumkan batas dan
tesnya.

## Dokumentasi

- [Demo offline](docs/index.html) (buka dari salinan repositori yang sudah diekstrak)
- [Arsitektur](docs/ARCHITECTURE.md)
- [Akses dan persetujuan](docs/access.md)
- [Kanal persetujuan](docs/approvals.md)
- [Model dan memori](docs/models.md)
- [Job dan alur kerja](docs/workflows.md)
- [Konektor dan integrasi](docs/integrations.md)
- [Desktop virtual](docs/desktop.md)
- [Instalasi Linux](docs/linux.md)
- [Opsi deployment](docs/DEPLOYMENT.md)
- [Kompatibilitas](docs/COMPATIBILITY.md)
- [Evaluasi](docs/EVALUATION.md)
- [Reliability](docs/RELIABILITY.md)
- [Metodologi performa](docs/PERFORMANCE.md)
- [Roadmap](docs/ROADMAP.md)
- [Audit](docs/AUDIT.md) dan [analisis pesaing](docs/COMPETITOR-ANALYSIS.md)
- [Keamanan](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Kontribusi

[Buka issue atau ajukan perubahan](CONTRIBUTING.md). Maintainer meninjau pull
request sebelum merge.

## Lisensi dan kredit

Hak cipta (c) 2026 kontributor AnywhereMCP. Kode dan dokumentasi asli proyek
tersedia di bawah [MIT](LICENSE), termasuk untuk penggunaan komersial.
Pertahankan pemberitahuan hak cipta dan izin di salinan atau bagian
substansial perangkat lunak. Komponen pihak ketiga memakai lisensinya
masing-masing.

Kami mendukung usaha kecil dan menengah (UKM) serta inisiatif sosial. Kami
hanya mengundang perusahaan besar untuk mempertimbangkan sponsor sukarela.

[Sponsor korporat](SPONSORS.md) | [Panduan merek](BRANDING.md)
