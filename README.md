# Mạng nơ-ron nhị phân (BNN) 64-32-10: phép XNOR + popcount thay phép nhân.

*Ứng dụng nhận dạng chữ số viết tay trên FPGA Arty A7-35T*


**Thiết kế hệ thống nhúng · Đề tài 90 · Nhóm J · `bnn_ip`**  
Ngô Anh Khương · DT070128 · L01

[Video demo](#demo) · [Chạy trên kit](#kit) · [Kết quả](#results) · [Báo cáo PDF](BAO_CAO_TKHTN_DT070128.pdf) · [Slide](BNN_DT070128_v3.pptx)

## 1. Giới thiệu đề tài

Người dùng viết một chữ số trên máy tính. Ứng dụng chuẩn hóa nét viết thành ảnh nhị phân 8 × 8 và gửi 64 bit đến FPGA. Lõi mạng nơ-ron nhị phân (BNN) tính điểm cho 10 lớp từ 0 đến 9. Máy tính hiển thị chữ số có điểm cao nhất và đối chiếu kết quả với mô hình Python.

Mục tiêu của đề tài là thiết kế một lõi IP có thể tái sử dụng qua AXI4-Lite và kiểm chứng kết quả ở ba bước gồm suy luận bằng Python, mô phỏng RTL trên Vivado XSim và chạy trên bo mạch.

**Để thử ngay**, tải [toàn bộ dự án](https://github.com/ngoanhkhuong/BNN_IP_ArtyA7_35T/archive/refs/heads/main.zip), giải nén và làm theo [mục 9](#kit). Kho mã đã có sẵn trọng số và bitstream.

<a id="demo"></a>
## 2. Video demo và ảnh phần cứng

**[Tải video nhận dạng trực tiếp trên Arty A7-35T](https://raw.githubusercontent.com/ngoanhkhuong/BNN_IP_ArtyA7_35T/main/demo/BNN_Arty_A7_35T_demo.mp4)** · MP4 · 39 giây · 720p · Không âm thanh

Trong video, theo dõi nét viết bên trái, ảnh 8 × 8 ở giữa và kết quả bên phải. Hai ảnh dưới đây ghi lại một lần thử với chữ số 3.

| Ứng dụng trên máy tính | Bo mạch Arty A7-35T |
|:---:|:---:|
| ![Nhận dạng chữ số 3 trên ứng dụng](bao_cao_latex/anh_thuc_hanh/6_ve_so.png) | ![Bốn LED trên kit biểu diễn số 3](bao_cao_latex/anh_thuc_hanh/6_kit.png) |
| FPGA trả về số **3**, đạt 29 điểm sau 50 chu kỳ. | Đọc từ LD7 đến LD4 được **0011**, tương ứng số 3. |

## 3. Thông số kỹ thuật

| Thành phần | Thông số |
|---|---|
| Bo mạch và linh kiện | Digilent Arty A7-35T · Artix-7 `xc7a35ticsg324-1L` |
| Mạng BNN | 64 đầu vào, 32 nơ-ron ẩn, 10 lớp đầu ra |
| Dữ liệu nhị phân | Mỗi điểm ảnh, trọng số và giá trị kích hoạt lớp ẩn chiếm 1 bit |
| Ngưỡng lớp ẩn | Số nguyên không dấu 7 bit |
| Độ lệch và điểm đầu ra | Độ lệch INT8 có dấu, điểm phân loại 9 bit có dấu |
| Giao tiếp | USB-UART 115.200 baud, 8N1 · AXI4-Lite 32 bit |
| Xung nhịp và độ trễ lõi | 100 MHz · 50 chu kỳ/ảnh · 0,5 µs/ảnh |
| Công cụ | Verilog · Vivado 2026.1 · XSim · Python 3.12 |

## 4. Kiến trúc hệ thống

```mermaid
flowchart TD
    A["Ứng dụng viết số trên máy tính"] --> B["Chuẩn hóa và nhị phân hóa ảnh 8 × 8"]
    B -->|USB-UART| C
    subgraph FPGA["Arty A7-35T · arty_top"]
        C["uart_axil"] <-->|AXI4-Lite| D["bnn_ip · Thanh ghi điều khiển và dữ liệu"]
        D -->|Ảnh 64 bit và START| E["bnn_core · XNOR và popcount"]
        F["ROM trọng số, ngưỡng và độ lệch"] --> E
        E -->|Nhãn, điểm và DONE| D
        D -->|Đọc RESULT| G["Bốn LED"]
    end
    C -->|USB-UART| H["Hiển thị kết quả và đối chiếu với Python"]
```

Máy tính ghi hai nửa của ảnh vào `IMG_LO` và `IMG_HI`, sau đó đặt bit `START` trong `CTRL`. Khi cờ `DONE` trong `STATUS` bằng 1, máy tính đọc `RESULT` và `CYCLES`. Mô-đun `arty_top` cập nhật LED khi giao dịch đọc `RESULT` hoàn tất.

## 5. Nguyên lý hoạt động của BNN

Với hai vectơ nhị phân dài *n*, quy ước bit 1 biểu diễn +1 và bit 0 biểu diễn −1. XNOR cho kết quả 1 ở những vị trí có hai bit giống nhau. Nếu popcount đếm được *m* vị trí giống nhau thì tích vô hướng bằng **2m − n**.

Ví dụ, với `1011` và `1001`, kết quả XNOR là `1101`. Có 3 vị trí trùng nhau và 1 vị trí khác nhau, nên tích vô hướng bằng 2.

1. **Lớp ẩn** — Mỗi nơ-ron so sánh 64 bit đầu vào với một hàng trọng số. Nếu số bit trùng nhau đạt ngưỡng đã tính từ BatchNorm và hàm dấu, nơ-ron xuất bit 1.
2. **Lớp đầu ra** — Với mỗi chữ số, lõi đếm số bit trùng giữa 32 bit lớp ẩn và trọng số tương ứng, rồi cộng độ lệch của lớp.
3. **Chọn nhãn** — Lõi giữ lớp có điểm cao nhất. Nếu hai lớp bằng điểm, lớp có chỉ số nhỏ hơn được chọn. Điểm này không phải xác suất.

Lõi suy luận bằng số nguyên với độ rộng khác nhau ở từng bước. Ở lớp đầu ra, số bit trùng nằm trong khoảng 0–32. Khi cộng với độ lệch INT8 từ −128 đến 127, tổng có thể nằm trong khoảng −128 đến 159. Lõi dùng 9 bit có dấu để biểu diễn toàn bộ khoảng này mà không bị tràn.

Hai lớp dùng chung khối XNOR và popcount. Trong 50 chu kỳ, lõi dành 32 chu kỳ để đưa lần lượt các nơ-ron ẩn vào đường ống và 10 chu kỳ cho lớp đầu ra. Các chu kỳ còn lại dùng để nhận lệnh, hoàn tất các phép tính trong đường ống và báo kết quả.

## 6. Cấu trúc mã nguồn

Giữ nguyên vị trí tương đối của hai thư mục `bnn` và `De tai 90 - bnn_ip` vì project Vivado tham chiếu đến mã RTL bằng đường dẫn tương đối.

| Đường dẫn từ thư mục gốc | Chức năng |
|---|---|
| [bnn/bnn.xpr](bnn/bnn.xpr) | Project chạy trên kit, mô-đun mức đỉnh là `arty_top` |
| [bnn/bnn.runs/impl_1](bnn/bnn.runs/impl_1) | Bitstream, báo cáo tài nguyên, định thời và công suất |
| [De tai 90 - bnn_ip/bnn_ip](De%20tai%2090%20-%20bnn_ip/bnn_ip) | Thư mục mã nguồn dùng cho các lệnh Python bên dưới |
| [bao_cao_latex](bao_cao_latex) | Mã LaTeX, hình ảnh và phụ lục báo cáo |

Trong thư mục mã nguồn, [rtl](De%20tai%2090%20-%20bnn_ip/bnn_ip/rtl) chứa Verilog, [tb](De%20tai%2090%20-%20bnn_ip/bnn_ip/tb) chứa testbench và [constraints](De%20tai%2090%20-%20bnn_ip/bnn_ip/constraints) chứa ràng buộc chân của bo mạch. Các thư mục [python](De%20tai%2090%20-%20bnn_ip/bnn_ip/python), [data](De%20tai%2090%20-%20bnn_ip/bnn_ip/data), [mem](De%20tai%2090%20-%20bnn_ip/bnn_ip/mem) và [results](De%20tai%2090%20-%20bnn_ip/bnn_ip/results) lần lượt chứa chương trình, dữ liệu, nội dung ROM và kết quả kiểm thử.

[vivado](De%20tai%2090%20-%20bnn_ip/bnn_ip/vivado) chứa các tập lệnh tạo và đóng gói IP. Trong [ip_output](De%20tai%2090%20-%20bnn_ip/bnn_ip/ip_output), `bnn_sim.xpr` dùng cho XSim, còn `bnn_demo.xpr` minh họa cách tích hợp IP trong Block Design.

## 7. Huấn luyện và xuất ROM

Chỉ thực hiện mục này khi muốn tạo lại mô hình. Nên dùng một bản sao dự án vì chương trình sẽ ghi đè trọng số, dữ liệu kiểm thử và nhật ký huấn luyện. Mở PowerShell tại thư mục gốc của bản sao.

```powershell
Set-Location "De tai 90 - bnn_ip/bnn_ip"
python -m pip install numpy scikit-learn pyserial pillow
python python/train_bnn.py
```

Chương trình đọc dữ liệu huấn luyện từ `data/`, thử 10 giá trị khởi tạo ngẫu nhiên và chọn mô hình theo tổng độ chính xác trên hai tập kiểm định. Kết quả được lưu vào `results/model.npz` và `results/train_log.json`.

| Tệp trong `mem/` | Nội dung |
|---|---|
| `w1.mem`, `th.mem` | Trọng số và ngưỡng của 32 nơ-ron ẩn |
| `w2.mem`, `b2.mem` | Trọng số và độ lệch của 10 lớp đầu ra |
| `img.mem`, `exp.mem` | Ảnh đầu vào và kết quả tham chiếu cho testbench |

**Sau khi đổi trọng số**, chạy tiếp hai lệnh sau từ cùng thư mục. Lệnh đầu tạo lại mã Verilog có ROM tích hợp cho XSim. Lệnh sau cập nhật bản sao các tệp nhớ mà project chạy kit sử dụng.

```powershell
python vivado/generate_ip_src.py
Copy-Item -Path ".\mem\*.mem" -Destination "..\..\bnn\bnn.srcs\sources_1\imports\mem\" -Force
```

Chạy lại XSim theo mục 8. Sau đó mở `bnn/bnn.xpr`, đặt lại lần chạy tổng hợp bằng **Reset Runs**, rồi chọn **Generate Bitstream**. Bitstream có sẵn trong kho vẫn chứa mô hình ban đầu cho đến khi được tạo lại.

## 8. Mô phỏng RTL trên Vivado XSim

1. Mở [bnn_sim.xpr](De%20tai%2090%20-%20bnn_ip/bnn_ip/ip_output/sim_project/bnn_sim.xpr) bằng Vivado 2026.1.
2. Trong **Simulation Sources**, kiểm tra mô-đun mức đỉnh là [tb_bnn_ip](De%20tai%2090%20-%20bnn_ip/bnn_ip/tb/tb_bnn_ip.v).
3. Chọn **Run Simulation → Run Behavioral Simulation**. Thêm các tín hiệu `start`, `busy`, `done`, `digit`, `score`, `cycles` và `irq` vào cửa sổ Wave.
4. Trong Tcl Console, chạy hai lệnh sau.

```tcl
restart
run all
```

[Nhật ký XSim đã lưu](De%20tai%2090%20-%20bnn_ip/bnn_ip/ip_output/sim_project/bnn_sim.sim/sim_1/behav/xsim/simulate.log) ghi nhận `CYCLES = 50`, `AXI4-Lite: 100 anh, 0 loi` và `PASS`. Testbench kiểm tra nhãn dự đoán và điểm cao nhất của 100 ảnh so với dữ liệu tham chiếu. Một ảnh vẫn có thể được mô hình phân loại sai dù RTL khớp hoàn toàn với Python.

[Xem dạng sóng của lõi](bao_cao_latex/hinh/xsim_core.png) · [Xem giao dịch AXI4-Lite](bao_cao_latex/hinh/xsim_axi.png)

<a id="kit"></a>
## 9. Triển khai trên FPGA và viết số trực tiếp

### Nạp bo mạch

1. Kết nối Arty A7-35T bằng cáp USB có đường truyền dữ liệu. Mở `bnn/bnn.xpr` trong Vivado.
2. Chọn **Open Hardware Manager → Open Target → Auto Connect**.
3. Chọn **Program Device**, trỏ đến [arty_top.bit](bnn/bnn.runs/impl_1/arty_top.bit) và nhấn **Program**.

### Mở ứng dụng

Mở **cửa sổ PowerShell mới tại thư mục gốc** của dự án. Dùng Python 3.12 có Tkinter.

```powershell
Set-Location "De tai 90 - bnn_ip/bnn_ip"
python -m pip install numpy scikit-learn pyserial pillow
python python/test_kit.py --list
```

`COM23` là ví dụ. Thay bằng cổng vừa tìm thấy trên máy của bạn. Các phép đo trong báo cáo dùng `COM19`. Đóng Tera Term hoặc chương trình khác đang giữ cổng đó.

```powershell
$port = "COM23"
python python/ve_so.py --port $port
```

Khi ứng dụng báo **Đã nối kit**, viết một chữ số rồi nhấn **Enter**. Đối chiếu kết quả trên màn hình với bốn LED. Nhấn **Ctrl+Z** để bỏ nét cuối hoặc **Esc** để xóa toàn bộ.

### Kiểm thử theo tập dữ liệu

Đóng ứng dụng viết số để giải phóng cổng COM. Chạy các lệnh sau trong cùng cửa sổ PowerShell. Mỗi lần chạy sẽ ghi đè CSV của tập tương ứng, nên sao lưu nhật ký cần giữ trước khi thử.

```powershell
python python/test_kit.py --port $port --tap digits --show 5
python python/test_kit.py --port $port --tap but
```

Lệnh đầu chạy đủ 1.797 ảnh và hiển thị chi tiết 5 ảnh đầu. Lệnh thứ hai chạy 3.498 mẫu nét bút. Kết quả mới nằm trong `results/kit_log_digits.csv` và `results/kit_log_but.csv`.

<a id="results"></a>
## 10. Kết quả thực nghiệm và tài nguyên

| Tập kiểm tra | Đúng nhãn thực tế | Độ chính xác | Sai lệch FPGA so với Python | Thời gian qua UART |
|---|---:|---:|---:|---:|
| OptDigits | 1.650/1.797 | 91,82% | 0/1.797 | 28,8 s |
| PenDigits | 3.128/3.498 | 89,42% | 0/3.498 | 56,0 s |

Kết quả hai lần chạy qua COM19 được ghi trong [ảnh chụp cửa sổ kiểm thử](bao_cao_latex/anh_thuc_hanh/CMD_digits_va_net_but.png). [Nhật ký PenDigits](De%20tai%2090%20-%20bnn_ip/bnn_ip/results/kit_log_but_thuc_nghiem.csv) lưu đủ 3.498 mẫu. [CSV OptDigits](De%20tai%2090%20-%20bnn_ip/bnn_ip/results/kit_log_digits.csv) hiện chỉ còn một mẫu chạy thử, nên số liệu toàn tập OptDigits trong bảng được trích từ ảnh chụp.

**Tốc độ xử lý** của riêng lõi theo lý thuyết là 100 MHz / 50 = 2 triệu ảnh/s khi được cấp dữ liệu liên tục. Tốc độ đo được của toàn hệ thống khoảng 62 ảnh/s, bao gồm xử lý trên máy tính, truyền UART và truy cập thanh ghi AXI4-Lite.

| Chỉ tiêu của hệ thống trên FPGA | Kết quả | Báo cáo Vivado |
|---|---:|---|
| Tài nguyên | 554 LUT, 589 thanh ghi, 0 DSP, 0 BRAM | [Utilization](bnn/bnn.runs/impl_1/arty_top_utilization_placed.rpt) |
| Độ dư thời gian thiết lập nhỏ nhất (WNS) tại 100 MHz | +4,488 ns | [Timing Summary](bnn/bnn.runs/impl_1/arty_top_timing_summary_routed.rpt) |
| Tổng công suất trên chip do Vivado ước tính | 0,072 W | [Power](bnn/bnn.runs/impl_1/arty_top_power_routed.rpt) |

## 11. Báo cáo, slide và tài liệu tham khảo

- [Báo cáo PDF](BAO_CAO_TKHTN_DT070128.pdf) — Chương 2–3 trình bày cơ sở toán và huấn luyện, chương 4 mô tả phần cứng, chương 5–6 trình bày kiểm chứng và thực nghiệm.
- [Slide thuyết trình](BNN_DT070128_v3.pptx) · [Mã nguồn LaTeX](bao_cao_latex) · [Hướng dẫn biên dịch XeLaTeX](bao_cao_latex/README.txt).
- Dữ liệu UCI — [Optical Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits) và [Pen-Based Recognition of Handwritten Digits](https://archive.ics.uci.edu/dataset/81/pen+based+recognition+of+handwritten+digits).
