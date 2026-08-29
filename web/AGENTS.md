# Hướng dẫn dành cho Agents

File này áp dụng cho toàn bộ repository. Mọi agent phải hoàn thành quy trình dưới đây trước khi phân tích, sửa code, tạo file, chạy lệnh làm thay đổi dữ liệu hoặc đưa ra phương án triển khai.

## 1. Đọc rules trước khi làm việc

1. Xác định phạm vi của yêu cầu và thư mục sẽ làm việc.
2. Tìm tất cả `AGENTS.md` áp dụng cho phạm vi đó, bắt đầu từ thư mục gốc và tiếp tục xuống các thư mục con. Quy tắc trong file gần file đang thao tác hơn được ưu tiên khi có xung đột.
3. Liệt kê các file trong `.agents/rules/` và đọc **đầy đủ nội dung của tất cả các file** trước khi thực hiện công việc. Không chỉ đọc tiêu đề, phần đầu file hoặc dựa vào tên file.
4. Hiện tại, tối thiểu phải đọc:
   - `.agents/rules/coding_rules.md`
   - `.agents/rules/tech_stack.md`
   - `.agents/rules/medical_article_translation_backlog_v2.md`
5. Nếu có rules mới được thêm vào `.agents/rules/`, chúng tự động trở thành tài liệu bắt buộc phải đọc; không cần cập nhật lại danh sách trên mới có hiệu lực.
6. Chỉ áp dụng những phần liên quan đến nhiệm vụ, nhưng không được bỏ qua việc đọc toàn bộ rules để phát hiện ràng buộc liên quan gián tiếp.

## 2. Kiểm tra và đọc skills

1. Kiểm tra danh sách skills được môi trường cung cấp và các thư mục skill cục bộ nếu tồn tại, ví dụ `.agents/skills/`, `.codex/skills/` hoặc đường dẫn skill được nêu trong phiên làm việc.
2. Chọn skill khi:
   - Người dùng gọi tên skill; hoặc
   - Mô tả của skill khớp rõ ràng với yêu cầu.
3. Trước khi dùng một skill, phải mở và đọc **toàn bộ `SKILL.md`** của skill đó.
4. Nếu `SKILL.md` dẫn tới file hướng dẫn, reference, template hoặc script bắt buộc, phải đọc các tài liệu cần thiết theo đúng chỉ dẫn trước khi hành động.
5. Không cần đọc mọi skill không liên quan. Tuy nhiên, skill được người dùng chỉ định là bắt buộc; nếu không tìm thấy hoặc không thể đọc, phải thông báo ngắn gọn và dùng phương án thay thế tốt nhất.
6. Khi nhiều skill cùng phù hợp, dùng tập skill nhỏ nhất bao phủ yêu cầu và tuân theo thứ tự mà các skill quy định.

## 3. Thứ tự ưu tiên khi có xung đột

Áp dụng chỉ dẫn theo thứ tự ưu tiên từ cao xuống thấp:

1. Chỉ dẫn hệ thống và chính sách an toàn của môi trường.
2. Yêu cầu trực tiếp, mới nhất của người dùng.
3. `AGENTS.md` gần file đang làm việc nhất.
4. `AGENTS.md` ở các thư mục cha, bao gồm file này.
5. Rules trong `.agents/rules/`.
6. Hướng dẫn trong skill đã chọn.
7. Quy ước hiện hữu có thể suy ra từ codebase.

Nếu hai chỉ dẫn cùng mức mâu thuẫn hoặc cách hiểu có thể làm thay đổi đáng kể kết quả, dừng lại và hỏi người dùng thay vì tự suy đoán.

## 4. Quy trình làm việc bắt buộc

Trước khi thay đổi:

- Tóm tắt nội bộ các ràng buộc liên quan từ rules và skills.
- Kiểm tra code, cấu trúc và tests hiện có trước khi đề xuất hoặc triển khai.
- Giữ nguyên thay đổi không liên quan của người dùng.

Trong khi thay đổi:

- Bám đúng kiến trúc, tech stack, business rules và Definition of Done đã quy định.
- Không mở rộng phạm vi ngoài yêu cầu nếu chưa có sự cho phép.
- Khi phát hiện rule hoặc skill mới có liên quan, tạm dừng thao tác, đọc đầy đủ rồi mới tiếp tục.

Sau khi thay đổi:

- Chạy các kiểm tra và tests phù hợp với mức độ ảnh hưởng.
- Đối chiếu kết quả với rules, skill và yêu cầu ban đầu.
- Báo cáo ngắn gọn file đã thay đổi, kiểm tra đã chạy, kết quả và mọi hạn chế còn lại.

## 5. Checklist trước khi bắt đầu

- [ ] Đã xác định phạm vi công việc.
- [ ] Đã đọc mọi `AGENTS.md` áp dụng.
- [ ] Đã liệt kê và đọc đầy đủ mọi file trong `.agents/rules/`.
- [ ] Đã kiểm tra danh sách skills khả dụng.
- [ ] Đã đọc đầy đủ `SKILL.md` và tài liệu bắt buộc của các skill liên quan.
- [ ] Đã xác định thứ tự ưu tiên và xử lý xung đột chỉ dẫn.
- [ ] Đã kiểm tra trạng thái hiện tại của code/tests trước khi sửa.

Không bắt đầu triển khai nếu checklist trên chưa hoàn tất.
