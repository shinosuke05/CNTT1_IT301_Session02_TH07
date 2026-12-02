"""Nghiệp vụ đối soát giao dịch cuối ngày giữa hệ thống cổng thanh toán VNPAY và sao kê ngân hàng.

Mỗi giao dịch là một list: [mã giao dịch, số tiền (đồng)]. Trong mỗi sổ, mã không trùng nhau;
thứ tự trong sổ là thứ tự ghi nhận, không xếp theo mã.
"""
import timeit

SAMPLE_SYSTEM = [["VP1001", 150000], ["VP1002", 2300000], ["VP1003", 89000], ["VP1005", 560000], ["VP1006", 1200000]]
SAMPLE_BANK = [["VP1006", 1200000], ["VP1001", 150000], ["VP1003", 98000], ["VP1004", 45000], ["VP1002", 2300000]]


def make_books():
    """Có sẵn. Trả về (bản sao sổ hệ thống, bản sao sao kê ngân hàng)."""
    return [tx[:] for tx in SAMPLE_SYSTEM], [tx[:] for tx in SAMPLE_BANK]


def make_big_books(n):
    """Có sẵn. Hai sổ giả lập khoảng n giao dịch, có vài giao dịch thiếu và lệch tiền, thứ tự xáo trộn."""
    system = [[f"VP{(k * 7919) % (n + 17):07d}", 10000 + k] for k in range(n)]
    bank = [[code, amount + (1 if k % 97 == 0 else 0)] for k, (code, amount) in enumerate(system) if k % 50]
    bank.reverse()
    return system, bank


def money(amount):
    """Có sẵn. 2300000 -> "2.300.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def _is_valid_code(code):
    """Kiểm tra mã giao dịch gồm 'VP' và từ 4 chữ số trở lên."""
    return len(code) >= 6 and code.startswith("VP") and code[2:].isdigit()


def _parse_positive_amount(amount_text):
    """Chuyển chuỗi số tiền thành số nguyên dương; sai báo ValueError."""
    if not isinstance(amount_text, str):
        raise ValueError("Số tiền phải là số nguyên dương")
    cleaned = amount_text.strip()
    if not cleaned.isdigit() or int(cleaned) <= 0:
        raise ValueError("Số tiền phải là số nguyên dương")
    return int(cleaned)


def add_tx(book, code_text, amount_text):
    """Thêm giao dịch vào cuối sổ, trả về giao dịch. Lỗi (sổ giữ nguyên):
    "Mã giao dịch phải gồm VP và 4 chữ số trở lên", "Mã <MÃ> đã có trong sổ", "Số tiền phải là số nguyên dương"."""
    code = code_text.strip().upper() if isinstance(code_text, str) else ""
    if not _is_valid_code(code):
        raise ValueError("Mã giao dịch phải gồm VP và 4 chữ số trở lên")

    for existing_code, _ in book:
        if existing_code == code:
            raise ValueError(f"Mã {code} đã có trong sổ")

    amount = _parse_positive_amount(amount_text)
    tx = [code, amount]
    book.append(tx)
    return tx


def summary(book):
    """(số giao dịch, tổng tiền)."""
    total_amount = 0
    for _, amount in book:
        total_amount += amount
    return len(book), total_amount


def reconcile_v1(system, bank):
    """Giải pháp 1. Trả về bộ (mã chỉ có ở hệ thống, mã chỉ có ở ngân hàng, list bộ (mã, tiền hệ thống, tiền ngân hàng)
    của các giao dịch lệch tiền); ba list đều xếp tăng dần theo mã; không làm đổi system, bank."""
    only_system = []
    only_bank = []
    mismatch = []

    # Quét tuyến tính từng giao dịch hệ thống sang sổ ngân hàng
    for sys_code, sys_amount in system:
        matched_bank_amount = None
        found = False
        for bank_code, bank_amount in bank:
            if bank_code == sys_code:
                matched_bank_amount = bank_amount
                found = True
                break
        if not found:
            only_system.append(sys_code)
        elif matched_bank_amount != sys_amount:
            mismatch.append((sys_code, sys_amount, matched_bank_amount))

    # Tìm các giao dịch chỉ xuất hiện ở sổ ngân hàng
    for bank_code, _ in bank:
        found_in_system = False
        for sys_code, _ in system:
            if sys_code == bank_code:
                found_in_system = True
                break
        if not found_in_system:
            only_bank.append(bank_code)

    only_system.sort()
    only_bank.sort()
    mismatch.sort(key=lambda item: item[0])
    return only_system, only_bank, mismatch


def reconcile_v2(system, bank):
    """Giải pháp 2: cùng đầu ra với reconcile_v1, cách làm khác và nhanh hơn rõ rệt khi sổ lớn."""
    sorted_system = sorted(system, key=lambda tx: tx[0])
    sorted_bank = sorted(bank, key=lambda tx: tx[0])

    only_system = []
    only_bank = []
    mismatch = []

    i = 0
    j = 0
    len_sys = len(sorted_system)
    len_bank = len(sorted_bank)

    # Duyệt đồng thời hai danh sách đã sắp xếp bằng hai con trỏ
    while i < len_sys and j < len_bank:
        sys_code, sys_amount = sorted_system[i]
        bank_code, bank_amount = sorted_bank[j]

        if sys_code < bank_code:
            only_system.append(sys_code)
            i += 1
        elif sys_code > bank_code:
            only_bank.append(bank_code)
            j += 1
        else:
            if sys_amount != bank_amount:
                mismatch.append((sys_code, sys_amount, bank_amount))
            i += 1
            j += 1

    while i < len_sys:
        only_system.append(sorted_system[i][0])
        i += 1

    while j < len_bank:
        only_bank.append(sorted_bank[j][0])
        j += 1

    return only_system, only_bank, mismatch


def benchmark(sizes, number=1):
    """Với từng n trong sizes, trên make_big_books(n): đo bằng timeit thời gian một lần reconcile_v1 và reconcile_v2 (ms).
    Trả về list bộ (n, ms giải pháp 1, ms giải pháp 2)."""
    results = []
    for n in sizes:
        sys_book, bank_book = make_big_books(n)
        ms_v1 = timeit.timeit(lambda: reconcile_v1(sys_book, bank_book), number=number) * 1000.0 / number
        ms_v2 = timeit.timeit(lambda: reconcile_v2(sys_book, bank_book), number=number) * 1000.0 / number
        results.append((n, ms_v1, ms_v2))
    return results