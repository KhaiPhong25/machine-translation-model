# MedEV English–Vietnamese machine translation

Repo này chuẩn bị 100.000 cặp câu y khoa EN–VI và fine-tune
`google/madlad400-3b-mt` bằng LoRA/BF16 trên Modal H100. Các job cloud được
tách theo mục tiêu trong `src/cache`, `src/finetune` và `src/evaluate`;
adapter và kết quả đánh giá được upload thẳng lên Hugging Face Hub, không tải
model về máy local.

```text
src/
├── cache/       # CPU-only: tải model và tokenize train/valid vào Volume
├── finetune/    # H100: load token cache, train LoRA, upload adapter
├── evaluate/    # H100: generate, BLEU/ChrF, upload metrics
└── common/      # Đọc .env, Modal resources và helper dùng chung
```

Khởi tạo môi trường local:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Dữ liệu

Các file trong `data/processed` có schema JSONL `id`, `input`, `target`:

- `train.jsonl`: 80.000 mẫu dùng để cập nhật LoRA.
- `valid.jsonl`: 10.000 mẫu dùng để chọn checkpoint theo validation loss.
- `test.jsonl`: 10.000 mẫu chỉ dùng để đánh giá trước và sau fine-tune.

## 1. Cấu hình `.env`

Tạo một Hugging Face access token có quyền ghi và tạo model repository tại
[https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens). Không commit token vào Git.

Repo có sẵn `.env.example`. Copy thành `.env` nếu file `.env` chưa tồn tại:

```powershell
Copy-Item .env.example .env
```

Điền token, Hugging Face repo và các thông số chạy vào `.env`:

```dotenv
HF_TOKEN=hf_your_write_token
HF_REPO_ID=YOUR_HF_USERNAME/medev-madlad400-3b-lora
HF_PRIVATE_REPO=true
HF_UPLOAD_PREDICTIONS=false

FINETUNE_EPOCHS=3
LEARNING_RATE=0.0001
TRAIN_BATCH_SIZE=32
VALIDATION_BATCH_SIZE=64
GRADIENT_ACCUMULATION_STEPS=1
MAX_SOURCE_LENGTH=200
MAX_TARGET_LENGTH=200
LORA_RANK=16
LORA_ALPHA=32

GENERATION_BATCH_SIZE=32
GENERATION_MAX_NEW_TOKENS=200
NUM_BEAMS=4
```

`.env` đã nằm trong `.gitignore`. Modal đọc file này ở máy local và truyền các
giá trị vào container như một ephemeral Secret; file `.env` không được đóng
gói trong image hay upload lên Hugging Face. Không cần tạo named Modal Secret.

Kiểm tra profile và environment:

```powershell
.\.venv\Scripts\modal.exe profile current
.\.venv\Scripts\modal.exe environment list
```

Pipeline tự tạo repo nếu chưa tồn tại. Đặt `HF_PRIVATE_REPO=false` nếu muốn repo
public.

## 2. Cache MADLAD-400 bằng CPU

Lệnh này cấp 16 CPU, tạo Modal Volume `medev-madlad-volume`, tải base model bằng
16 download worker vào `/vol/huggingface`, rồi tokenize train/valid bằng 16 process và
lưu Arrow dataset vào `/vol/tokenized`. Không yêu cầu GPU:

```powershell
.\.venv\Scripts\modal.exe run -e final-SL -n medev-cache -m src.cache.app
```

Chạy lại cache khi đổi train/valid hoặc `MAX_SOURCE_LENGTH`/
`MAX_TARGET_LENGTH`. Cache path chứa fingerprint dữ liệu và length nên không
tái sử dụng nhầm phiên bản. Kiểm tra Volume bằng:

```powershell
.\.venv\Scripts\modal.exe volume ls -e final-SL medev-madlad-volume
```

Training và evaluation đặt `local_files_only=True`, vì vậy chúng sẽ dừng với
lỗi nếu cache chưa có thay vì âm thầm tải model trong lúc H100 đang tính phí.

## 3. Đánh giá baseline trước fine-tune

Chạy test set 10.000 mẫu với beam search 4 và upload metric lên
`evaluations/baseline` trong Hugging Face model repo:

```powershell
.\.venv\Scripts\modal.exe run -e final-SL -d -n medev-baseline -m src.evaluate.app::baseline
```

Theo dõi detached job:

```powershell
.\.venv\Scripts\modal.exe app logs medev-baseline -f -e final-SL
```

`metrics.json` luôn được upload. `predictions.jsonl` luôn được giữ trong Modal
Volume nhưng chỉ upload lên HF khi `HF_UPLOAD_PREDICTIONS=true`. Metric dùng
SacreBLEU 2.3.1 với BLEU tokenizer `13a`, exponential smoothing và ChrF
character order 6/word order 0, tương ứng protocol trong paper MADLAD-400.

## 4. Fine-tune LoRA/BF16 trong 3 epoch

Chỉ `train.jsonl` cập nhật LoRA. `valid.jsonl` được dùng sau mỗi epoch để chọn
checkpoint có validation loss thấp nhất:

```powershell
.\.venv\Scripts\modal.exe run -e final-SL -d -n medev-finetune -m src.finetune.app
```

Theo dõi training:

```powershell
.\.venv\Scripts\modal.exe app logs medev-finetune -f -e final-SL
```

Cấu hình mặc định:

- H100, BF16 và TF32.
- LoRA `r=16`, `alpha=32`, dropout `0.05`, target modules `q` và `v`.
- Batch/device 32, không gradient accumulation, effective batch size 32.
- Validation batch 64; 12 persistent data workers với prefetch để giảm thời
  gian H100 chờ CPU.
- Gom các mẫu có độ dài gần nhau để giảm dynamic padding và tăng throughput.
- Learning rate `1e-4`, warmup ratio `0.03`, fused AdamW.
- Source/target length 200.
- Seed 42, evaluation/save sau mỗi epoch.

Checkpoint trung gian được giữ trong Modal Volume. Sau khi train, thư mục
adapter tốt nhất, tokenizer, model card, `training_metadata.json`,
`training_log.json` và `training_log.csv` được upload vào root của Hugging Face
repo. Hai file log chứa toàn bộ `Trainer.log_history` (train loss mỗi 25 step,
validation loss và throughput theo epoch) để xem lại hoặc vẽ biểu đồ sau này.
Base model 3B không bị upload lại. Nếu repo đã
có `README.md`, pipeline giữ nguyên file đó thay vì ghi đè. Metadata còn lưu
GPU utilization, power draw và peak VRAM do `nvidia-smi` lấy mẫu mỗi 5 giây.

## 5. Đánh giá sau fine-tune

Dùng chính Hugging Face repo ở bước train làm PEFT adapter:

```powershell
.\.venv\Scripts\modal.exe run -e final-SL -d -n medev-final-eval -m src.evaluate.app::finetuned
```

Theo dõi job:

```powershell
.\.venv\Scripts\modal.exe app logs medev-final-eval -f -e final-SL
```

Kết quả được upload vào `evaluations/finetuned`. So sánh hai file sau trên
Hugging Face Hub:

```text
evaluations/baseline/metrics.json
evaluations/finetuned/metrics.json
```

Mỗi run lưu SHA-256 của test set và fingerprint của toàn bộ generation config.
Post-evaluation kiểm tra fingerprint baseline trước khi load model; nếu test,
length, batch, beam hoặc protocol khác nhau thì job dừng và yêu cầu chạy lại
baseline. File finetuned có `delta_vs_baseline` được tính tự động.

## Xử lý sự cố và kiểm soát chi phí

- Luôn chạy cache CPU trước khi bật H100.
- Có thể bỏ `-d` để terminal chờ và hiển thị toàn bộ log trực tiếp.
- Nếu evaluation bị out-of-memory, giảm `GENERATION_BATCH_SIZE` trong `.env`;
  không đổi beam/length chỉ cho một trong hai lần đánh giá.
- Xem các app đang chạy bằng
  `.\.venv\Scripts\modal.exe app list -e final-SL`.
- Dừng một app ngoài ý muốn bằng
  `.\.venv\Scripts\modal.exe app stop APP_ID_OR_NAME -e final-SL`.
- Không xóa Volume trước khi adapter đã xuất hiện đầy đủ trên Hugging Face Hub.
