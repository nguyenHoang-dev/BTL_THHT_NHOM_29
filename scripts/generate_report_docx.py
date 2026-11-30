"""
Script tạo Báo cáo Tổng hợp Word (.docx) cho Chủ đề 10 (Nhiệm vụ của Sinh viên 1 - Nhóm trưởng).
Xuất ra tệp: docs/Bao_cao_Tong_hop_Chu_de_10.docx
"""

from __future__ import annotations

from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DOCX = PROJECT_ROOT / "docs" / "Bao_cao_Tong_hop_Chu_de_10.docx"


def set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tc_pr.append(shd)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    hdr_cells = table.rows[0].cells
    for idx, h_text in enumerate(headers):
        hdr_cells[idx].text = ""
        p = hdr_cells[idx].paragraphs[0]
        run = p.add_run(h_text)
        run.bold = True
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        set_cell_shading(hdr_cells[idx], "1E3A5F")

    for r_idx, row_data in enumerate(rows, start=1):
        row_cells = table.rows[r_idx].cells
        bg = "F8FAFC" if r_idx % 2 == 0 else "FFFFFF"
        for c_idx, val in enumerate(row_data):
            row_cells[c_idx].text = ""
            p = row_cells[c_idx].paragraphs[0]
            run = p.add_run(val)
            run.font.size = Pt(10)
            if c_idx == 0:
                run.bold = True
            set_cell_shading(row_cells[c_idx], bg)

    doc.add_paragraph()


def add_heading_1(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=1)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)


def add_heading_2(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=2)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)


def add_bullet(doc: Document, bold_prefix: str, content: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    r1 = p.add_run(bold_prefix)
    r1.bold = True
    p.add_run(content)


def build_report() -> None:
    doc = Document()

    # Thiết lập lề trang chuẩn báo cáo học thuật
    for section in doc.sections:
        section.top_margin = Cm(2.2)
        section.bottom_margin = Cm(2.2)
        section.left_margin = Cm(2.8)
        section.right_margin = Cm(2.0)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)

    # TRANG TIÊU ĐỀ
    p_org = doc.add_paragraph()
    p_org.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_org = p_org.add_run("HỌC PHẦN: NHẬP MÔN TÍCH HỢP HỆ THỐNG\nBÁO CÁO BÀI TẬP LỚN")
    r_org.bold = True
    r_org.font.size = Pt(14)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run(
        "CHỦ ĐỀ 10: ĐÁNH GIÁ TIGHT COUPLING VÀ LOOSE COUPLING\nTRONG THIẾT KẾ TÍCH HỢP HỆ THỐNG"
    )
    r_title.bold = True
    r_title.font.size = Pt(16)
    r_title.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run(
        "Thực nghiệm đối chứng A/B trên bài toán tích hợp Hệ thống Học vụ (Academic) – Tài chính (Finance)"
    )
    r_sub.italic = True
    r_sub.font.size = Pt(11.5)

    add_styled_table(
        doc,
        ["Thành viên", "Vai trò", "Phạm vi nhiệm vụ phụ trách"],
        [
            [
                "Sinh viên 1 (Nhóm trưởng)",
                "Kiến trúc & Phiên bản A",
                "Thiết kế kiến trúc tổng thể A & B; xây dựng hai dịch vụ lõi Academic & Finance (Flask + SQLite); hoàn thiện Phiên bản A; tổng hợp báo cáo & README.",
            ],
            [
                "Sinh viên 2",
                "Middleware & Phiên bản B",
                "Triển khai RabbitMQ (Durable Queue, Persistent Message), xây dựng Integration Adapter, Canonical Contract và tách cấu hình .env cho Phiên bản B.",
            ],
            [
                "Sinh viên 3",
                "QA Kiểm thử & Lý thuyết",
                "Xây dựng kịch bản kiểm thử tự động/Postman cho 4 tình huống biến động, thu thập log đối chứng A vs B và chuyên đề phản biện HTTP vs MQ.",
            ],
        ],
    )

    # CHƯƠNG 1
    add_heading_1(doc, "CHƯƠNG 1. CƠ SỞ LÝ THUYẾT VỀ COUPLING, COHESION VÀ CÁC CHIỀU PHỤ THUỘC")

    add_heading_2(doc, "1.1. Khái niệm Coupling và Cohesion trong Tích hợp Ứng dụng")
    doc.add_paragraph(
        "Trong kiến trúc phần mềm và tích hợp hệ thống doanh nghiệp (Enterprise Application Integration - EAI), "
        "Coupling (độ phụ thuộc/kết dính liên hệ thống) đo lường mức độ mà một ứng dụng phụ thuộc vào tri thức nội bộ, "
        "vị trí vật lý, trạng thái hoạt động hoặc quy tắc xử lý của một ứng dụng khác. Ngược lại, Cohesion (độ gắn kết nội tại) "
        "phản ánh mức độ các thành phần bên trong cùng một dịch vụ tập trung giải quyết duy nhất một miền trách nhiệm nghiệp vụ rõ ràng."
    )
    doc.add_paragraph(
        "Một kiến trúc tích hợp bền vững hướng tới nguyên lý Low/Loose Coupling (giảm thiểu hiệu ứng gợn sóng - ripple effect khi có thay đổi) "
        "song hành cùng High Cohesion (mỗi dịch vụ tự chủ hoàn toàn dữ liệu và quy tắc nghiệp vụ thuộc thẩm quyền của mình)."
    )

    add_heading_2(doc, "1.2. Năm chiều phụ thuộc (5 Dimensions of Coupling) giữa các ứng dụng")
    add_bullet(
        doc,
        "1. Phụ thuộc giao diện (Interface Coupling): ",
        "Mức độ hệ thống nguồn gọi trực tiếp vào API/phương thức nội bộ đặc thù của hệ thống đích thay vì giao tiếp qua hợp đồng chuẩn hoặc lớp trung gian (Adapter/Gateway).",
    )
    add_bullet(
        doc,
        "2. Phụ thuộc cấu trúc dữ liệu (Data Format / Schema Coupling): ",
        "Mức độ ràng buộc vào tên trường, kiểu dữ liệu và cấu trúc gói tin riêng của đích (ví dụ trường 'so_tin' đổi thành 'total_credits' làm gãy luồng gọi).",
    )
    add_bullet(
        doc,
        "3. Phụ thuộc vị trí dịch vụ (Location Coupling): ",
        "Việc gắn cứng (hardcode) địa chỉ IP, tên miền, cổng (Port) của dịch vụ đích ngay trong mã nguồn thay vì cấu hình ngoài (.env), DNS/Service Discovery hoặc Message Broker.",
    )
    add_bullet(
        doc,
        "4. Phụ thuộc thời điểm hoạt động (Temporal Coupling): ",
        "Yêu cầu cả hai hệ thống nguồn và đích phải đồng thời trực tuyến và phản hồi ngay trong cùng một chu kỳ yêu cầu đồng bộ (Synchronous Blocking).",
    )
    add_bullet(
        doc,
        "5. Phụ thuộc quy tắc nghiệp vụ (Business Logic Coupling): ",
        "Hệ thống nguồn sao chép và tự thực thi công thức nghiệp vụ của hệ thống đích (ví dụ Academic tự nhân đơn giá học phí thay cho Finance), gây sai lệch dữ liệu khi quy tắc nghiệp vụ thay đổi.",
    )

    add_heading_2(doc, "1.3. Ảnh hưởng của mức phụ thuộc đến Thay đổi, Bảo trì và Mở rộng")
    add_bullet(
        doc,
        "Khả năng thay đổi & bảo trì (Maintainability): ",
        "Ở mô hình Tight Coupling, mỗi thay đổi cục bộ bên Finance (nâng cấp cổng dịch vụ, đổi tên trường JSON, cập nhật biểu phí tín chỉ) đều buộc đội phát triển Academic phải sửa mã nguồn, kiểm thử hồi quy và triển khai lại.",
    )
    add_bullet(
        doc,
        "Khả năng mở rộng & chịu lỗi (Scalability & Resilience): ",
        "Ở mô hình đồng bộ chặt, độ trễ của hệ thống đích cộng dồn trực tiếp vào thời gian chờ của người dùng cuối; sự cố ngừng dịch vụ ở đích gây tê liệt dây chuyền (cascading failure). Khi cần tích hợp thêm N hệ thống mới (Thư viện, LMS...), mô hình điểm-nối-điểm tạo ra ma trận phụ thuộc phức tạp.",
    )

    add_heading_2(
        doc,
        "1.4. Phản biện Kiến trúc: 'Không kết luận HTTP luôn chặt và Message Queue luôn lỏng'",
    )
    doc.add_paragraph(
        "Mức độ Coupling không do công nghệ truyền tải (HTTP hay AMQP/RabbitMQ) tự động quyết định, mà do cách thiết kế hợp đồng dữ liệu, cơ chế định vị, phân tách trách nhiệm nghiệp vụ và phương thức xử lý:"
    )
    add_styled_table(
        doc,
        ["Phương thức", "Khi nào trở thành Tight Coupling?", "Khi nào đạt Loose Coupling?"],
        [
            [
                "HTTP / REST API",
                "Hardcode IP:Port trong code; gọi đồng bộ chặn luồng; gửi JSON theo schema nội bộ của đích; tự tính toán sẵn logic nghiệp vụ của đích.",
                "Định vị qua cấu hình ngoài / API Gateway / Service Discovery; quản lý phiên bản hợp đồng (API Versioning + Tolerant Reader); trả mã 202 Accepted xử lý bất đồng bộ kèm Webhook/Outbox.",
            ],
            [
                "Message Queue (RabbitMQ)",
                "Producer gắn cứng địa chỉ Broker; nhúng thẳng tên trường nội bộ và công thức tính học phí của Consumer vào gói tin JSON mà không có Canonical Contract hay Adapter.",
                "Tách địa chỉ ra .env; chuẩn hóa Hợp đồng thông điệp (Canonical Event) chỉ chứa dữ liệu sự kiện gốc; dùng Durable Queue giảm phụ thuộc thời gian và Integration Adapter hấp thụ biến đổi schema.",
            ],
        ],
    )

    # CHƯƠNG 2
    add_heading_1(doc, "CHƯƠNG 2. THIẾT KẾ KIẾN TRÚC THỰC NGHIỆM ĐỐI CHỨNG (ACADEMIC – FINANCE)")

    add_heading_2(doc, "2.1. Bài toán Nghiệp vụ và Cơ sở dữ liệu Tự trị")
    doc.add_paragraph(
        "Luồng nghiệp vụ chuẩn: Sinh viên thực hiện đăng ký học phần tại Academic Service (Port 5000). Hệ thống cần trao đổi thông tin sang Finance Service (Port 5001) để khởi tạo khoản thu công nợ học phí tương ứng. Để phản ánh đúng môi trường tích hợp thực tế, hai dịch vụ sử dụng hai tệp cơ sở dữ liệu SQLite hoàn toàn tách biệt:"
    )
    add_bullet(
        doc,
        "Academic DB (data/academic.db): ",
        "Gồm các bảng SinhVien, HocPhan và DangKyHocPhan (lưu mã giao dịch, phiên bản A/B, trạng thái đồng bộ SYNCED/QUEUED/FAILED và thời gian phản hồi thực tế tính bằng mili-giây).",
    )
    add_bullet(
        doc,
        "Finance DB (data/finance.db): ",
        "Gồm bảng CauHinhHocPhi (lưu đơn giá chuẩn 500.000 VNĐ/tín chỉ theo học kỳ) và bảng CongNoHocPhi (có ràng buộc UNIQUE trên ma_giao_dich để đảm bảo tính lũy đẳng Idempotency).",
    )

    add_heading_2(doc, "2.2. Thiết kế Phiên bản A – Phụ thuộc chặt (Sinh viên 1 triển khai)")
    doc.add_paragraph(
        "Trong mô-đun services/academic_service/version_a_client.py, Academic gọi đồng bộ trực tiếp HTTP POST tới http://127.0.0.1:5001/api/v1/create-fee. Năm điểm phụ thuộc chặt được thiết lập rõ ràng gồm: (1) Hardcode URL cổng 5001; (2) Gọi thẳng URI nội bộ của Finance; (3) Tự nhân hoc_phi = so_tin * 500000; (4) Đóng gói JSON {'ma_sv', 'so_tin', 'hoc_phi'} theo định dạng riêng của Finance; (5) Chờ đồng bộ phản hồi từ Finance trước khi trả kết quả cho sinh viên."
    )

    add_heading_2(doc, "2.3. Thiết kế Phiên bản B – Phụ thuộc lỏng (Kiến trúc chuẩn cho Sinh viên 2)")
    doc.add_paragraph(
        "Phiên bản B tách rời các chiều phụ thuộc thông qua 4 cơ chế: (1) Đưa toàn bộ địa chỉ kết nối RabbitMQ và Finance URL ra tệp cấu hình ngoài (.env); (2) Định nghĩa Hợp đồng thông điệp chuẩn Canonical Event 'course.registered' chỉ chứa {event_id, student_id, course_code, semester, credits}; (3) Lưu trữ bền vững trên RabbitMQ (durable=True, delivery_mode=2); (4) Đặt lớp Integration Adapter đứng trước Finance để ánh xạ trường dữ liệu động (ví dụ ánh xạ credits -> so_tin hoặc total_credits) và để Finance tự tính tổng học phí theo bảng CauHinhHocPhi."
    )

    # CHƯƠNG 3
    add_heading_1(doc, "CHƯƠNG 3. KẾT QUẢ THỰC NGHIỆM 4 TÌNH HUỐNG BIẾN ĐỘNG (A vs B)")
    doc.add_paragraph(
        "Bảng dưới đây tổng hợp chi tiết các lỗi phát sinh, khả năng tiếp nhận yêu cầu của hệ thống và các thành phần bắt buộc phải chỉnh sửa ở từng tình huống biến động theo đúng yêu cầu của đề tài:"
    )

    add_styled_table(
        doc,
        [
            "Tình huống biến động",
            "Chiều phụ thuộc kiểm chứng",
            "Phiên bản A (Tight Coupling)\nLỗi phát sinh | Tiếp nhận | Thành phần phải sửa",
            "Phiên bản B (Loose Coupling)\nHành vi | Tiếp nhận | Thành phần phải sửa",
        ],
        [
            [
                "1. Thay đổi địa chỉ đích\n(Finance đổi Port 5001 -> 5002)",
                "Location Coupling &\nInterface Coupling",
                "• Lỗi: ConnectionRefusedError (HTTP 502 tại Academic).\n• Tiếp nhận: Thất bại hoàn toàn.\n• Phải sửa: Sửa trực tiếp hằng số URL trong mã nguồn version_a_client.py của Academic và khởi động lại dịch vụ.",
                "• Lỗi tại Academic: Không có lỗi.\n• Tiếp nhận: Academic vẫn nhận đăng ký bình thường.\n• Phải sửa: Chỉ cập nhật biến FINANCE_TARGET_URL trong tệp .env của Integration Adapter (không sửa code Academic).",
            ],
            [
                "2. Đổi cấu trúc trường dữ liệu\n(Finance đổi 'so_tin' -> 'total_credits')",
                "Data Format /\nSchema Coupling",
                "• Lỗi: HTTP 400 Bad Request - KeyError: 'total_credits'.\n• Tiếp nhận: Giao dịch đồng bộ bị từ chối.\n• Phải sửa: Bắt buộc sửa cấu trúc dictionary JSON trong mã nguồn Academic.",
                "• Lỗi tại Academic: Không ảnh hưởng (vẫn phát Canonical 'credits').\n• Tiếp nhận: Tiếp nhận bình thường.\n• Phải sửa: Chỉ đổi quy tắc ánh xạ FINANCE_CREDITS_FIELD_NAME=total_credits tại cấu hình của Adapter.",
            ],
            [
                "3. Tăng độ trễ phản hồi\n(Finance chèn time.sleep(10))",
                "Temporal Coupling\n(Hiệu năng đồng bộ)",
                "• Lỗi/Hiện tượng: Luồng xử lý Academic bị treo cứng ~10.000 ms (hoặc ReadTimeout nếu vượt ngưỡng).\n• Tiếp nhận: Cực chậm, gây nghẽn kết nối người dùng.\n• Phải sửa: Không thể khắc phục nếu giữ mô hình gọi đồng bộ trực tiếp.",
                "• Lỗi/Hiện tượng: Không bị treo; Academic phản hồi 202 Accepted trong vài mili-giây ngay khi RabbitMQ nhận tin.\n• Tiếp nhận: Tức thì, mượt mà.\n• Phải sửa: Không cần sửa thành phần nào; độ trễ được cô lập ở tầng tiêu thụ nền của Adapter.",
            ],
            [
                "4. Thay đổi trạng thái Finance\n(Tắt hẳn Finance, đăng ký, rồi bật lại)",
                "Temporal Coupling\n(Khả năng chịu lỗi)",
                "• Lỗi: ConnectionRefusedError.\n• Tiếp nhận: Thất bại; mất hoàn toàn dữ liệu công nợ bên Finance và không tự phục hồi khi Finance bật lại.\n• Phải sửa: Phải thực hiện đối soát/nhập bù thủ công hoặc viết thêm cơ chế retry.",
                "• Lỗi tại Academic: Không có lỗi.\n• Tiếp nhận: Academic vẫn ghi nhận đăng ký; thông điệp nằm an toàn trong Durable Queue và tự động đồng bộ sang Finance ngay khi Finance khởi động lại.\n• Phải sửa: Không cần sửa đổi.",
            ],
            [
                "5. Mở rộng: Đổi đơn giá tín chỉ\n(Finance tăng 500k -> 650k/TC)",
                "Business Logic Coupling &\nCohesion",
                "• Hiện tượng: Academic vẫn tự nhân giá cứng 500k -> gửi hoc_phi = 1.500.000đ thay vì 1.950.000đ (sai lệch công nợ 450.000đ).\n• Phải sửa: Phải sửa công thức tính tiền ngay trong code của hệ thống Học vụ.",
                "• Hiện tượng: Academic chỉ gửi credits = 3; Finance tự tra bảng CauHinhHocPhi và tính chuẩn 1.950.000đ.\n• Phải sửa: Không phải sửa Academic hay Adapter.",
            ],
        ],
    )

    p_note = doc.add_paragraph()
    r_note = p_note.add_run(
        "[Vị trí dành cho Sinh viên 2 & Sinh viên 3 chèn bổ sung ảnh chụp màn hình Log thực nghiệm Postman / RabbitMQ Queue ở Giai đoạn 3]"
    )
    r_note.italic = True
    r_note.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    # CHƯƠNG 4
    add_heading_1(doc, "CHƯƠNG 4. ĐÁNH ĐỔI KIẾN TRÚC (TRADE-OFFS) CỦA PHIÊN BẢN B")
    doc.add_paragraph(
        "Mặc dù Phiên bản B giải quyết hiệu quả các chiều phụ thuộc và tăng khả năng chịu lỗi, kiến trúc này không phải 'viên đạn bạc' cho mọi bài toán mà đi kèm ba sự đánh đổi kỹ thuật quan trọng:"
    )
    add_bullet(
        doc,
        "1. Gia tăng độ phức tạp hạ tầng và vận hành (Operational Complexity): ",
        "Hệ thống phát sinh thêm các thành phần trung gian (RabbitMQ Message Broker và tiến trình Integration Adapter). Đội vận hành phải cấu hình cụm hàng đợi bền vững, giám sát dung lượng hàng đợi, thiết lập cơ chế retry có giới hạn và hàng đợi thư chết (Dead-Letter Queue - DLQ) cho các thông điệp lỗi định dạng không thể xử lý.",
    )
    add_bullet(
        doc,
        "2. Đánh đổi về tính nhất quán dữ liệu – Nhất quán cuối cùng (Eventual Consistency) & Tính lũy đẳng (Idempotency): ",
        "Ở Phiên bản A, ngay khi sinh viên nhận kết quả 201 Created, công nợ bên Finance chắc chắn đã được ghi xong (Immediate Consistency trong phạm vi giao dịch thành công). Ở Phiên bản B, tồn tại một khoảng trễ nhất định (từ vài chục mili-giây đến vài phút nếu Finance đang bảo trì) mà sinh viên đã đăng ký môn thành công tại Academic nhưng sổ cái Finance chưa hiển thị công nợ ngay lập tức. Hơn nữa, cơ chế chuyển phát ít nhất một lần (At-least-once delivery) của Broker có thể gửi lặp thông điệp khi mạng chập chờn; vì vậy Finance Service bắt buộc phải kiểm tra khóa duy nhất ma_giao_dich (Idempotency Key) để không cộng trùng học phí của sinh viên.",
    )
    add_bullet(
        doc,
        "3. Chi phí truy vết và gỡ lỗi phân tán (Distributed Tracing): ",
        "Thay vì nhận mã lỗi HTTP trực tiếp trong một ngăn xếp lời gọi (call stack) như Phiên bản A, luồng dữ liệu ở Phiên bản B đi qua Academic -> Exchange -> Queue -> Adapter -> Finance. Để theo dõi một giao dịch thất bại, hệ thống bắt buộc phải gắn mã định danh tương quan (correlation_id / event_id) xuyên suốt mọi bản ghi log của các thành phần.",
    )

    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT_DOCX))
    print(f"Đã xuất thành công tệp báo cáo Word tại: {OUTPUT_DOCX}")


if __name__ == "__main__":
    build_report()
