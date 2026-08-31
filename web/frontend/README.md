# MedEV Frontend — Next.js Medical Translation UI

Frontend là giao diện Next.js cho hệ thống dịch nội dung y khoa Anh–Việt. Ứng dụng gọi FastAPI qua REST API và hỗ trợ authentication, article discovery, search/sort/pagination, favorites, translation, history và PDF export.

## Tech stack

- Next.js 15 App Router.
- React 19.
- TypeScript 5.
- Tailwind CSS 3.
- Phosphor Icons.
- Vitest, Testing Library và jsdom.
- Multi-stage Docker production image.

## Cấu trúc

```text
frontend/
├── app/
│   ├── articles/              # listing và detail
│   ├── auth/                  # login/register
│   ├── favorites/
│   ├── history/
│   ├── profile/
│   ├── translate/             # workspace, progress và result
│   ├── globals.css
│   ├── layout.tsx
│   └── page.tsx               # homepage
├── components/                # header, navigation, cards, provider
├── lib/
│   ├── api-client.ts          # typed API client + token refresh
│   └── api-client.test.ts
├── .env.local.example
├── Dockerfile
├── docker-compose.yml
├── package.json
└── package-lock.json
```

## Yêu cầu

- Node.js 22.
- npm đi kèm Node.js.
- FastAPI backend đang chạy tại `http://localhost:8000` hoặc một URL khác có thể truy cập từ browser.
- Port 3000 chưa bị chiếm.

Backend, PostgreSQL và translation endpoint phải được chuẩn bị trước nếu muốn chạy flow end-to-end. Xem `../backend/README.md`.

## Flow development bằng npm

### 1. Tạo environment file

Từ thư mục `web/frontend`:

```powershell
Copy-Item .env.local.example .env.local
```

Nội dung mặc định:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

Biến này là public browser configuration và phải bao gồm API prefix `/api/v1`. Không thêm dấu `/` cuối URL cũng được; API client tự chuẩn hóa.

### 2. Cài dependency tái lập từ lock file

```powershell
npm.cmd ci
```

Dùng `npm ci` cho project clone mới và CI vì lệnh này cài đúng phiên bản trong `package-lock.json`. Chỉ dùng `npm install` khi chủ động cập nhật dependency/lock file.

### 3. Start development server

```powershell
npm.cmd run dev
```

Mở <http://localhost:3000>.

### 4. Dừng development server

Nhấn `Ctrl+C` trong terminal đang chạy Next.js.

Không chạy đồng thời npm development server và frontend Docker vì cả hai dùng port 3000.

## Flow production bằng Docker

Docker build cần API URL tại build time vì `NEXT_PUBLIC_API_URL` được nhúng vào browser bundle.

Tạo `web/frontend/.env`:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

Build và start:

```powershell
docker compose up -d --build
docker compose ps
docker compose logs -f frontend
```

Mở <http://localhost:3000>.

Sau khi đổi `NEXT_PUBLIC_API_URL`, phải build lại image:

```powershell
docker compose up -d --build frontend
```

Dừng frontend Docker:

```powershell
docker compose down
```

## Application flow

```text
Homepage
  → load featured articles
  → browse/search/sort/paginate article list
  → open article detail
  → login/register nếu chưa authenticated
  → save favorite hoặc translate article
  → show Vietnamese + original English
  → save article translation history
  → reopen result from History
  → export bilingual PDF
```

Ngoài article flow, `/translate` cho phép nhập text tiếng Anh trực tiếp. Text translation trả kết quả nhưng không tạo article history record và không có PDF; PDF chỉ áp dụng cho stored article translation.

## Routes

| Route | Chức năng | Authentication |
|---|---|---|
| `/` | Homepage và featured article discovery | Không bắt buộc |
| `/articles` | Search, sort, pagination | Không bắt buộc |
| `/articles/[articleId]` | Article detail | Không bắt buộc để đọc |
| `/auth` | Login và registration | Guest |
| `/favorites` | Danh sách bài báo đã lưu | Bắt buộc |
| `/history` | Translation history | Bắt buộc |
| `/profile` | Trạng thái account và logout | Một phần yêu cầu login |
| `/translate` | Dịch article hoặc text nhập tay | Bắt buộc để dịch |
| `/translate/progress` | Tải article và thực hiện translation | Bắt buộc |
| `/translate/result` | Stored translation result và PDF | Bắt buộc |

## API client và session

`lib/api-client.ts` cung cấp typed client cho:

```text
authApi
articlesApi
favoritesApi
translationsApi
```

Access token và refresh token được lưu trong browser `localStorage`. Với request protected:

```text
Request với Bearer access token
  → nếu 401: gọi /auth/refresh một lần
  → lưu token pair mới
  → retry request ban đầu một lần
  → nếu refresh thất bại: clear local session
```

Không đặt secret backend hoặc private token trong biến `NEXT_PUBLIC_*`; mọi biến có prefix này có thể xuất hiện trong browser bundle.

## Demo end-to-end

Trước khi demo:

- Kaggle/ngrok model API còn hoạt động.
- Backend health trả OK.
- Database đã migration và seed.
- Frontend dùng đúng `NEXT_PUBLIC_API_URL`.

Flow đề xuất:

1. Mở homepage và kiểm tra article cards.
2. Mở Articles, thử search, sort và pagination.
3. Đăng nhập `user@example.com / 12345678`.
4. Mở article detail và add favorite.
5. Chọn `Translate article`.
6. Xem Vietnamese result và original English.
7. Export PDF.
8. Mở History và mở lại translation.
9. Mở Favorites và remove favorite.
10. Thử `/translate` với một câu y khoa nhập tay.

## Scripts

| Command | Mục đích |
|---|---|
| `npm.cmd run dev` | Next.js development server |
| `npm.cmd run build` | Production build |
| `npm.cmd run start` | Chạy production build đã tạo |
| `npm.cmd test` | Chạy Vitest một lần |
| `npm.cmd run lint` | Chạy lint script được khai báo trong package |

## Kiểm thử và build verification

Cài dependency trước:

```powershell
npm.cmd ci
```

Chạy test:

```powershell
npm.cmd test
```

Chạy production build để kiểm tra TypeScript và Next.js compilation:

```powershell
npm.cmd run build
```

Test hiện có bao phủ API client, header/navigation, article card, article list/detail, translate page và profile behavior. Repository hiện chưa có Playwright end-to-end suite; demo E2E cần chạy thủ công theo flow phía trên.

## Trạng thái chức năng

Đã kết nối backend:

- Login/register/logout và refresh token.
- Article list/detail, search, sort và pagination.
- Favorites.
- Text/article translation.
- Translation history/detail.
- PDF export cho article translation.

Chưa có API tương ứng trong backend hiện tại:

- Load/update profile details.
- Change password và forgot password.
- Admin management screens.

Profile page hiện chỉ hiển thị trạng thái session, số favorite trong session và logout. Đây không phải lỗi cấu hình frontend; các profile/admin API chưa tồn tại trong backend.

## Troubleshooting

### Browser báo Failed to fetch hoặc connection refused

1. Kiểm tra <http://localhost:8000/api/v1/health>.
2. Kiểm tra `.env.local` có `/api/v1`.
3. Restart `npm run dev` sau khi đổi environment variable.

### CORS error

Backend `.env` phải cho phép frontend origin:

```dotenv
HTK_CORS_ALLOWED_ORIGINS=http://localhost:3000
```

Sau đó restart/recreate backend.

### Port 3000 đã được dùng

Không chạy frontend Docker và npm server cùng lúc. Kiểm tra Docker:

```powershell
docker ps --filter publish=3000
```

Nếu muốn dùng npm development, dừng Docker frontend:

```powershell
docker compose down
```

### Login thành công nhưng request tiếp tục 401

- Kiểm tra JWT secret/backend không thay đổi giữa các request.
- Clear localStorage rồi đăng nhập lại nếu backend database hoặc JWT secret vừa reset.
- Kiểm tra `/api/v1/auth/refresh` trong Swagger.

### Translation báo endpoint unavailable

Đây là response từ backend. Kiểm tra Kaggle session, ngrok `/health` và backend `HTK_TRANSLATION_ENDPOINT_URL`.

### Docker vẫn gọi API URL cũ

`NEXT_PUBLIC_API_URL` được nhúng lúc build. Sửa `.env` rồi build lại image, không chỉ restart container.
