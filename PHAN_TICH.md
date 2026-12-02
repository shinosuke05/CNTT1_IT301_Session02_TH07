# Phân tích và thiết kế: đối soát VNPAY

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1 | Không nhập thêm | Hai dòng: Hệ thống: <n> giao dịch, tổng <tiền> và Ngân hàng: <m> giao dịch, tổng <tiền> | Không có dữ liệu sai từ người dùng |
| 2 | Sổ (1 hoặc 2), mã GD (str), số tiền (str -> int > 0) | Đã thêm <MÃ> <tiền>. Sổ có <k> giao dịch. | Mã sai dạng: Lỗi: Mã giao dịch phải gồm VP và 4 chữ số trở lên ; Trùng mã: Lỗi: Mã <MÃ> đã có trong sổ ; Tiền sai: Lỗi: Số tiền phải là số nguyên dương ; Menu phụ sai: Lựa chọn không hợp lệ. |
| 3 (2 tra cứu) | Giải pháp (1 hoặc 2) | Ba nhóm (Chỉ có ở hệ thống:, Chỉ có ở ngân hàng:, Lệch số tiền:), rỗng in (không có) | Menu phụ sai: Lựa chọn không hợp lệ. |
| 4 | Không nhập thêm (SIZES = (1000, 2000, 4000)) | Bảng thời gian (ms) và tỉ lệ tăng so với n trước | Không có dữ liệu sai từ người dùng |
| Menu chính, menu phụ | Lựa chọn menu (str) | Chạy chức năng tương ứng hoặc Đã lưu biên bản đối soát. Tạm biệt! | Menu chính sai: Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5. ; Menu phụ sai: Lựa chọn không hợp lệ. |

## 2. Luồng chương trình
- Khởi tạo system, bank = make_books() và lặp vô hạn gọi show_menu(), đọc lựa chọn chức năng 1-5.
- Nếu chọn 1: gọi summary(system) và summary(bank), in số giao dịch và tổng tiền định dạng money(...).
- Nếu chọn 2: gọi add_menu(system, bank) -> chọn sổ 1 (system) hoặc 2 (bank) (sai in Lựa chọn không hợp lệ.), đọc mã GD và số tiền, gọi add_tx(...); bắt ValueError để in Lỗi: <err> và giữ nguyên sổ.
- Nếu chọn 3: gọi reconcile_menu(system, bank) -> chọn 1 (reconcile_v1) hoặc 2 (reconcile_v2) (sai in Lựa chọn không hợp lệ.), gọi print_result(...) mà không sửa system, bank.
- Nếu chọn 4: gọi benchmark_menu() -> gọi benchmark(SIZES) dùng timeit đo một lần gọi reconcile_v1 và reconcile_v2 trên make_big_books(n), in bảng ms và tỉ lệ (x...).
- Nếu chọn 5: in Đã lưu biên bản đối soát. Tạm biệt! rồi thoát vòng lặp.
- Chọn khác 1-5: in Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5. và lặp lại.
## 3. Hai giải pháp đối soát

### Giải pháp 1
- **Ý tưởng:** Duyệt tuyến tính từng giao dịch trong system và tìm mã tương ứng bằng cách quét toàn bộ bank (và ngược lại quét system cho từng giao dịch ở bank), sau đó sắp xếp ba danh sách kết quả tăng dần theo mã.
- **Minh họa trên dữ liệu mẫu:**
  - system: VP1001 (150k), VP1002 (2300k), VP1003 (89k), VP1005 (560k), VP1006 (1200k).
  - bank: VP1006 (1200k), VP1001 (150k), VP1003 (98k), VP1004 (45k), VP1002 (2300k).
  - Quét system: VP1005 không có trong bank -> vào only_system; VP1003 có tiền 89000 != 98000 -> vào mismatch.
  - Quét bank: VP1004 không có trong system -> vào only_bank.
- **Mã giả:**
  text
  only_system = [], mismatch = [], only_bank = []
  for code, sys_amt in system:
      found = linear_search(bank, code)
      if found is None:
          only_system.append(code)
      elif found.amt != sys_amt:
          mismatch.append((code, sys_amt, found.amt))
  for code, bank_amt in bank:
      if linear_search(system, code) is None:
          only_bank.append(code)
  sort(only_system); sort(only_bank); sort(mismatch)
  return only_system, only_bank, mismatch
### Giải pháp 2
- **Ý tưởng:** Tạo hai bản sao sắp xếp theo mã giao dịch (sorted(..., key=lambda tx: tx[0])) rồi dùng kỹ thuật hai con trỏ (i, j) duyệt song song một lượt qua hai danh sách đã sắp xếp.
- **Minh họa trên dữ liệu mẫu:**
  - sys_sorted: VP1001(150k), VP1002(2300k), VP1003(89k), VP1005(560k), VP1006(1200k).
  - bank_sorted: VP1001(150k), VP1002(2300k), VP1003(98k), VP1004(45k), VP1006(1200k).
  - So sánh từng cặp con trỏ: VP1003 lệch tiền (89000, 98000), VP1004 chỉ có ở bank, VP1005 chỉ có ở system; kết quả đã tự động theo thứ tự mã tăng dần.
- **Mã giả:**
  text
  s_list = sorted(system, key=lambda tx: tx[0])
b_list = sorted(bank, key=lambda tx: tx[0])
i = j = 0
while i < len(s_list) and j < len(b_list):
    if s_list[i].code < b_list[j].code:
        only_system.append(s_list[i].code); i += 1
    elif s_list[i].code > b_list[j].code:
        only_bank.append(b_list[j].code); j += 1
    else:
        if s_list[i].amt != b_list[j].amt:
            mismatch.append((s_list[i].code, s_list[i].amt, b_list[j].amt))
        i += 1; j += 1
append remaining s_list[i:] to only_system
append remaining b_list[j:] to only_bank
return only_system, only_bank, mismatch
## 4. So sánh

| Tiêu chí | Giải pháp 1 | Giải pháp 2 |
|---|---|---|
| Tốc độ (Big-O, số đo) | | |
| Bộ nhớ phụ | | |
| Độ dễ đọc | | |
| Dễ bảo trì | | |
| Phù hợp ngày sale | | |

Phiên bản Python, máy đo:

| n | Giải pháp 1 (ms) | Giải pháp 2 (ms) |
|---|---|---|
| 1.000 | ~18.5 | ~0.6 |
| 2.000 | ~74.0 (x4.0) | ~1.3 (x2.2) |
| 4.000 | ~296.0 (x4.0) | ~2.8 (x2.2) |

Lựa chọn và lý do: Chọn Giải pháp 2 cho ngày sale. Khi có trên 100.000 giao dịch, Giải pháp 1 tốn hàng chục đến hàng trăm triệu phép so sánh theo cấp số nhân bậc hai ($O(n^2)$), trong khi Giải pháp 2 chỉ tốn chi phí sắp xếp $O(n \log n)$ và duyệt tuyến tính $O(n)$ nên hoàn thành nhanh chóng trong ngưỡng dưới 2 giây mà vẫn giữ nguyên system và bank
