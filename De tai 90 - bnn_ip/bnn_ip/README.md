# Mạng nơ-ron nhị phân (BNN) 64-32-10: phép XNOR + popcount thay phép nhân.

*Ứng dụng nhận dạng chữ số viết tay trên FPGA Arty A7-35T*


Đề 90, nhóm J. Suy luận bằng XNOR + popcount, không dùng phép nhân, giao tiếp AXI4-Lite.

## 1. Kiểm thử trên Arty A7-35T

Dùng Vivado 2026.1 và cáp micro-USB có đường truyền dữ liệu. Nạp [bitstream của dự án](../../bnn/bnn.runs/impl_1/arty_top.bit) qua Hardware Manager theo [hướng dẫn chạy trên kit](../../README.md#kit). Khi ngắt nguồn, FPGA mất cấu hình đã nạp qua JTAG.

Mở PowerShell tại thư mục chứa README này. Các lệnh bên dưới dùng Python 3.12.

```powershell
python -m pip install numpy scikit-learn pyserial pillow
python python/test_kit.py --list
```

Thay `COM23` bằng cổng vừa liệt kê. Các lần đo trong báo cáo dùng `COM19`. Đóng ứng dụng viết số và các chương trình khác đang giữ cổng trước khi kiểm thử.

```powershell
$port = "COM23"
python python/test_kit.py --port $port --tap digits --show 5
python python/test_kit.py --port $port --tap but
```

Lệnh đầu chạy toàn bộ OptDigits và hiển thị chi tiết 5 ảnh đầu. Lệnh sau chạy PenDigits. Mỗi lần chạy ghi đè `results/kit_log_digits.csv` hoặc `results/kit_log_but.csv`. Hãy sao lưu nhật ký cần giữ trước khi chạy lại.

Đối chiếu nhãn dự đoán và điểm cao nhất của FPGA với kết quả tham chiếu trong `mem/exp.mem`. Khi đọc thanh ghi `RESULT`, bốn LED từ LD7 đến LD4 hiển thị chữ số dự đoán theo thứ tự từ bit cao đến bit thấp.

Nếu chưa có kit, dùng `python python/test_kit.py --gia-lap` để kiểm tra chương trình giao tiếp với mô hình Python. Phép thử này không đo kết quả trên FPGA.

| Hiện tượng | Cách xử lý |
|---|---|
| Không mở được cổng COM | Chạy lại `--list` và đóng chương trình đang dùng cổng. |
| Kit không trả dữ liệu hoặc ID sai | Kiểm tra cáp, cổng và bitstream đã nạp. |
| Điểm FPGA lệch so với Python | Kiểm tra phiên bản ROM, bitstream và dữ liệu tham chiếu theo mục 3. |

## 2. Chương trình viết số 8×8

```bash
python python/ve_so.py                # mở cửa sổ, chọn cổng COM rồi bấm Kết nối
python python/ve_so.py --port COM23    # nối kit ngay khi mở
```

1. Viết một chữ số bằng chuột hoặc bút cảm ứng ở ô bên trái và nhấn Enter. Nhấn Esc để xóa hoặc Ctrl+Z để bỏ nét cuối.
2. Chương trình đổi nét vẽ thành ảnh 8×8, gửi 64 bit xuống kit rồi hiện kết quả. Có thể bấm từng ô 8×8 để sửa.
3. Bấm số đúng ở hàng dưới để lưu mẫu vào `results/chu_viet.csv` và xem tỉ lệ đúng.

Chưa nối kit thì chương trình tính bằng mô hình Python và ghi rõ như vậy. Khi đã nối, chương trình so kit với mô hình ở từng lần viết.
Cần `numpy`, thêm `pyserial` nếu nối kit. `tkinter` có sẵn trong Python trên Windows; trên Ubuntu cài `python3-tk`.
Theo mục 7.3 của báo cáo, chữ số có tỉ lệ nhận dạng đúng thấp nhất là số 9 trên OptDigits (81%) và số 8 trên PenDigits (83%).

## 3. Mô phỏng trên Vivado XSim và cập nhật ROM

### Kiểm chứng RTL

1. Mở [bnn_sim.xpr](ip_output/sim_project/bnn_sim.xpr) bằng Vivado 2026.1. Kiểm tra mô-đun mức đỉnh là [tb_bnn_ip](tb/tb_bnn_ip.v).
2. Chọn **Run Simulation → Run Behavioral Simulation**. Mở [bnn_wave.wcfg](ip_output/sim_project/bnn_wave.wcfg) để dùng lại cấu hình hiển thị hoặc thêm `start`, `busy`, `done`, `digit`, `score`, `cycles` và `irq` vào Wave.
3. Trong Tcl Console, chạy `restart` rồi `run all` để tạo lại dữ liệu dạng sóng. Tệp cấu hình chỉ lưu cách hiển thị tín hiệu.

[Nhật ký XSim](ip_output/sim_project/bnn_sim.sim/sim_1/behav/xsim/simulate.log) ghi nhận 100 ảnh, 0 lỗi, 50 chu kỳ và kết thúc tại 66.250 ns. Xem [dạng sóng lõi](../../bao_cao_latex/hinh/xsim_core.png) và [giao dịch AXI4-Lite](../../bao_cao_latex/hinh/xsim_axi.png). Nhật ký này được lưu trước khi bỏ các lệnh xuất dạng sóng cũ khỏi testbench. Chưa có nhật ký chạy lại sau thay đổi đó.

### Huấn luyện lại

Bản trình diễn đã có sẵn trọng số. Nếu muốn huấn luyện lại, dùng một bản sao của dự án vì chương trình sẽ thay thế các tệp trong `mem/` và kết quả huấn luyện. Từ thư mục chứa README này, chạy trong PowerShell.

```powershell
python python/train_bnn.py
python vivado/generate_ip_src.py
Copy-Item -Path ".\mem\*.mem" -Destination "..\..\bnn\bnn.srcs\sources_1\imports\mem\" -Force
```

Lệnh thứ hai nhúng trọng số mới vào mã Verilog trong `vivado/ip_src/` cho XSim. Lệnh cuối cập nhật bản sao các tệp nhớ trong dự án chạy kit. Chạy lại XSim, mở [bnn.xpr](../../bnn/bnn.xpr), đặt lại lần tổng hợp bằng **Reset Runs**, chọn **Generate Bitstream** rồi nạp bitstream mới. Nếu dùng IP đóng gói, đóng gói lại từ nguồn đã cập nhật.

Có thể chạy `python python/cv_search.py` để khảo sát cấu hình trước khi huấn luyện và `python python/export_c.py` để xuất dữ liệu cho chương trình C sau khi huấn luyện.

## 4. Dữ liệu và biện pháp hạn chế quá khớp

| Bộ UCI | Phát triển (huấn luyện và kiểm định) | Kiểm tra (người viết khác) |
| --- | --- | --- |
| OptDigits, ảnh chữ số viết tay trên giấy | `data/optdigits.tra`, 3823 ảnh | `load_digits` của scikit-learn, 1797 ảnh |
| PenDigits, dữ liệu nét bút | `data/pendigits.tra`, 7494 mẫu, trọng số 0,6 | `data/pendigits.tes`, 3498 mẫu |

- `load_digits` chính là `optdigits.tes`, nên không được trộn vào tập huấn luyện.
- Thêm 300 số 1 tổng hợp vẽ bằng một nét thẳng, vì bộ nét bút hầu như chỉ có số 1 có móc.
- Ảnh được `chuan_hoa()` (hiệu chỉnh độ nghiêng và chuẩn hóa chiều rộng) trên PC trước khi nhị phân hóa, cả lúc học lẫn lúc dùng.
- Tham số chọn bằng kiểm định chéo 5 khối trên phần huấn luyện. Hai tập kiểm tra không tham gia chọn mô hình.

Nguồn: E. Alpaydin, C. Kaynak, Optical Recognition of Handwritten Digits, UCI, 1998; E. Alpaydin, F. Alimoglu, Pen-Based Recognition of Handwritten Digits, UCI, 1998.
Các tệp trong `data/` được khôi phục từ bản đã chuẩn hóa trong gói R `PPCI`. Số mẫu mỗi lớp khớp với UCI, tập kiểm tra OptDigits khớp hoàn toàn với scikit-learn.

## 5. Kết quả

| Mục | Giá trị |
| --- | --- |
| Huấn luyện | 92,9% |
| Kiểm định trên OptDigits / PenDigits | 93,5% / 91,0% |
| **Kiểm tra trên OptDigits / PenDigits** | **91,82% / 89,42%** |
| Vivado XSim RTL IP, 100 ảnh | 0 sai lệch, PASS |
| Độ trễ | 50 chu kỳ |
| Tài nguyên Vivado Implementation (Slice LUT / FF) | IP 372 / 405, toàn mạch Arty 554 / 589 |

Trên COM19, FPGA phân loại đúng 1.650/1.797 ảnh OptDigits trong 28,8 giây và 3.128/3.498 mẫu PenDigits trong 56,0 giây. Nhãn dự đoán và điểm cao nhất khớp với Python trên cả hai tập. [Nhật ký PenDigits](results/kit_log_but_thuc_nghiem.csv) lưu đủ 3.498 mẫu. [CSV OptDigits](results/kit_log_digits.csv) chỉ còn một mẫu, nên kết quả toàn tập dựa trên [ảnh chụp cửa sổ kiểm thử](../../bao_cao_latex/anh_thuc_hanh/CMD_digits_va_net_but.png).

## 6. Triển khai và giới hạn kiểm chứng

Dự án trong giao diện Vivado đã tạo bitstream và chạy trên kit. Hai lệnh dưới đây là phương án chạy tự động trong Vivado Tcl Shell, chưa được kiểm chứng ở chế độ batch.

```shell
vivado -mode batch -source vivado/build.tcl
vivado -mode batch -source vivado/program.tcl
```

Các ví dụ viết trực tiếp minh họa hoạt động của ứng dụng. Độ chính xác trong bảng được tính trên các tập kiểm tra có nhãn. Chương trình `sw/bnn_board.c` dành cho MicroBlaze mới được biên dịch thử.

## 7. Tài nguyên và đóng gói IP

Vivado báo cáo 554 LUT (534 LUT logic và 20 LUT bộ nhớ), 589 thanh ghi, 0 BRAM và 0 DSP. Sau định tuyến, WNS đạt 4,488 ns và WHS đạt 0,088 ns. Tổng công suất ước tính là 0,072 W, trong đó phần động là 0,010 W. Xem [các báo cáo Vivado](../../bnn/bnn.runs/impl_1).

Tập lệnh [package_ip.tcl](vivado/package_ip.tcl) đóng gói mã trong `vivado/ip_src/`. Tệp [component.xml](ip_output/repo/bnn_ip_1_0/component.xml) xác định IP `edu.bnn:user:bnn_ip:1.0`, revision 2. Tập lệnh [demo_ip.tcl](vivado/demo_ip.tcl) tạo Block Design minh họa. Trong dự án này, IP chưa kết nối với AXI master, xung nhịp và reset. Dự án chạy trên kit sử dụng mô-đun mức đỉnh `arty_top`.
