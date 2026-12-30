Thiết kế hệ thống nhúng — Đề tài 90 — DT070128
Tệp chính là BAO_CAO_TKHTN_DT070128.tex. Dùng XeLaTeX (TeX Live đầy đủ).
Trong Overleaf, chọn New Project > Upload Project, tải ZIP và chọn trình biên dịch XeLaTeX.
Khi biên dịch cục bộ, mở thư mục chứa tệp chính và chạy
latexmk -xelatex BAO_CAO_TKHTN_DT070128.tex
Hoặc chạy xelatex ba lần để cập nhật mục lục và các tham chiếu chéo.
Phông chữ ưu tiên là Liberation Serif và Liberation Mono. Nếu thiếu, hệ thống dùng TeX Gyre Termes và TeX Gyre Cursor.

so_lieu.tex chứa các thông số thực nghiệm. so_do.tex định nghĩa kiểu trình bày sơ đồ.
hinh/ chứa mã LaTeX của sơ đồ và biểu đồ, dữ liệu hình, biểu trưng và ảnh Vivado.
anh_thuc_hanh/ chứa ảnh phần cứng và các kết quả thực nghiệm.
code/ chứa mã dùng cho phụ lục, không phải toàn bộ dự án FPGA.
