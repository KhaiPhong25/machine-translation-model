# MedEV Medical Translation Monorepo

Repository này chứa toàn bộ hệ thống dịch Anh–Việt cho nội dung y khoa:

```text
.
├── model/  # dữ liệu, notebook, fine-tuning, evaluation và Kaggle inference API
└── web/    # FastAPI backend, Next.js frontend, PostgreSQL và PDF export
```

## Model

Xem [model/README.md](model/README.md) để chuẩn bị dữ liệu, fine-tune LoRA, đánh giá model và
chạy Kaggle/ngrok inference API.

## Web

Xem [web/backend/README.md](web/backend/README.md) để lấy API ngrok, cấu hình môi trường, build
database/backend/frontend, seed bài báo y khoa và vận hành hệ thống.
