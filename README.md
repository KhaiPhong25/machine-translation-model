# MedEV — English–Vietnamese Medical Translation

MedEV là đồ án ứng dụng NLP dùng mô hình Transformer để dịch nội dung y khoa từ tiếng Anh sang tiếng Việt. Repository chứa dataset song ngữ, notebook xử lý dữ liệu, pipeline fine-tune LoRA và đánh giá, một model inference API chạy trên GPU, FastAPI backend, Next.js frontend và PostgreSQL.

## Kết quả chính

| Thành phần             | Thông tin                                                                                     |
| ------------------------ | ---------------------------------------------------------------------------------------------- |
| Bài toán               | Machine Translation: English → Vietnamese                                                     |
| Miền dữ liệu          | Y khoa, sức khỏe và bài báo khoa học                                                     |
| Base model               | `google/madlad400-3b-mt`                                                                     |
| Phương pháp fine-tune | LoRA, BF16, 3 epoch                                                                            |
| Dataset sau xử lý      | 80.000 train / 10.000 validation / 10.000 test                                                 |
| Baseline                 | BLEU 37,75 / chrF 54,04                                                                        |
| Fine-tuned               | BLEU 46,63 / chrF 61,88                                                                        |
| Mức cải thiện         | +8,87 BLEU / +7,84 chrF                                                                        |
| LoRA adapter             | [NguyenAn05/MedEV-MADLAD400-3B-LoRA](https://huggingface.co/NguyenAn05/MedEV-MADLAD400-3B-LoRA) |

Kết quả chi tiết nằm trong:

- `model/results/evaluation/baseline/metrics.json`
- `model/results/evaluation/finetune/metrics.json`
- `model/results/training_metadata.json`
- `model/results/training_log.json`

## Kiến trúc hệ thống

```text
Browser
  ↓
Next.js frontend (port 3000)
  ↓
FastAPI backend (port 8000)
  ├── PostgreSQL (port 5432)
  ├── Europe PMC API (seed bài báo Open Access)
  └── Translation endpoint
        └── MADLAD-400 3B + MedEV LoRA trên GPU Kaggle/Hugging Face
```

Backend không tải model 3B về máy chạy web. Model được triển khai riêng trên GPU và backend gọi endpoint qua HTTP. Cách demo miễn phí được tài liệu hóa bằng Kaggle Notebook và ngrok.

## Cấu trúc repository

```text
.
├── model/
│   ├── data/raw/                 # corpus EN–VI ban đầu
│   ├── data/processed/           # train/valid/test JSONL sau xử lý
│   ├── notebooks/                # EDA/cleaning và Kaggle inference API
│   ├── results/                  # training log, predictions và metrics
│   ├── scripts/                  # helper kiểm tra dữ liệu
│   └── src/                      # fine-tune, evaluate và common utilities
├── web/
│   ├── backend/                  # FastAPI, SQLAlchemy, Alembic, PostgreSQL
│   └── frontend/                 # Next.js, TypeScript, Tailwind CSS
└── Transformer_Based_NLP_Application.md
```

## Dependency và công cụ

| Phần              | Runtime chính                        | File dependency                                                  |
| ------------------ | ------------------------------------- | ---------------------------------------------------------------- |
| Data/model local   | Python, Jupyter, Modal                | `model/requirements.txt`                                       |
| Model container    | PyTorch, Transformers, Datasets, PEFT | `model/src/common/runtime.py`                                  |
| Backend            | Python 3.12, FastAPI                  | `web/backend/pyproject.toml`, `web/backend/uv.lock`          |
| Hosted HF endpoint | PyTorch, Transformers, PEFT           | `web/backend/deployment/huggingface_endpoint/requirements.txt` |
| Frontend           | Node.js 22, Next.js 15                | `web/frontend/package.json`, `package-lock.json`             |

Docker Desktop là phương án khuyến nghị để chạy PostgreSQL và backend, đặc biệt trên Windows vì WeasyPrint cần GTK/Pango.

## Flow sử dụng nhanh

### 1. Khởi chạy model inference

Import `model/notebooks/kaggle_inference.ipynb` vào Kaggle, bật GPU và Internet, thêm ngrok token, sau đó chạy toàn bộ cell. Notebook trả về URL dạng:

```text
https://example.ngrok-free.app/translate
```

Giữ Kaggle session chạy trong suốt thời gian demo.

### 2. Khởi chạy backend và database

```powershell
cd web\backend
Copy-Item .env.example .env
```

Điền URL `/translate` ở bước 1 vào `HTK_TRANSLATION_ENDPOINT_URL`, sau đó:

```powershell
docker compose build api
docker compose up -d database
docker compose run --rm api alembic upgrade head
docker compose run --rm api seed-auth-data
docker compose run --rm api seed-open-access-articles
docker compose up -d api adminer
```

Swagger: [http://localhost:8000/docs](http://localhost:8000/docs)

### 3. Khởi chạy frontend

```powershell
cd ..\frontend
Copy-Item .env.local.example .env.local
npm.cmd ci
npm.cmd run dev
```

Mở [http://localhost:3000](http://localhost:3000) và đăng nhập bằng tài khoản demo:

```text
user@example.com / 12345678
```

### 4. Demo end-to-end

```text
Kaggle/ngrok model API
  → Backend + PostgreSQL
  → Frontend
  → Đăng nhập
  → Chọn bài báo hoặc nhập văn bản tiếng Anh
  → Dịch sang tiếng Việt
  → Xem history / favorites / export PDF
```

Hướng dẫn chi tiết:

- [Model, dataset, fine-tune, evaluation và inference](model/README.md)
- [Backend, database và flow chạy toàn hệ thống](web/backend/README.md)
- [Frontend development, build và test](web/frontend/README.md)

## Kiểm thử

Backend:

```powershell
cd web\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\ruff.exe check .
```

Frontend:

```powershell
cd web\frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
```

## Giới hạn và lưu ý tái lập

- URL ngrok miễn phí thay đổi khi Kaggle session khởi động lại; cập nhật backend `.env` và recreate API container sau mỗi lần đổi URL.
- `model/src/finetune` tải tokenized dataset và base model từ Modal Volume. Repository hiện không chứa entrypoint `src.cache.app`, vì vậy không thể tạo một Modal cache hoàn toàn mới chỉ bằng các lệnh đang có trong source. Các training/evaluation artifact đã hoàn thành vẫn được lưu trong `model/results` và trên Hugging Face.
- Metadata nguồn upstream và giấy phép của raw corpus không được nhúng trong các file dữ liệu hiện tại. Nhóm cần trình bày chính xác thông tin provenance này trong report/bộ nộp thay vì suy đoán.
- Không commit `.env`, Hugging Face token, ngrok token hoặc JWT secret thật.
