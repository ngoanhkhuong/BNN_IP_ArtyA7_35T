# Mạng nơ-ron nhị phân (BNN) 64-32-10: phép XNOR + popcount thay phép nhân.

*Ứng dụng nhận dạng chữ số viết tay trên FPGA Arty A7-35T*


Đề 90, nhóm J. Suy luận bằng XNOR + popcount, không dùng phép nhân, giao tiếp AXI4-Lite.

## 1. Test trên kit Arty A7-35T

Cần Vivado (có hỗ trợ Artix-7), cáp micro-USB, Python 3. Chạy mọi lệnh tại thư mục gốc `bnn_ip`.

```bash
pip install numpy scikit-learn pyserial
vivado -mode batch -source vivado/build.tcl      # tạo build/arty_top.bit và các báo cáo
vivado -mode batch -source vivado/program.tcl    # nạp qua USB
python python/test_kit.py --list                 # xem cổng COM của kit
python python/test_kit.py --port COM5            # chạy 1797 ảnh digits, thay COM5 cho đúng
python python/test_kit.py --port COM5 --tap but  # chạy 3498 mẫu nét bút
python python/test_kit.py --port COM5 --show 5   # hiện ảnh và kết quả
```

Trên Windows, chạy lệnh `vivado` trong "Vivado Tcl Shell".

Đạt khi in: `Lệch so với mô phỏng: 0`, `Nhận đúng nhãn: 1650/1797 = 91.82%` (nét bút: `3128/3498 = 89.42%`), chu kỳ `[50]`, `ĐẠT`.
Bốn đèn LD7..LD4 hiện chữ số vừa nhận ở dạng nhị phân (LD7 là bit cao). Kết quả từng ảnh ghi vào `results/kit_log_<tap>.csv`.

Chưa có kit: `python python/test_kit.py --gia-lap` chạy thử script với mô hình Python.

| Lỗi | Cách xử lý |
| --- | --- |
| Kit trả 0 byte | Sai cổng COM, chưa nạp bitstream, hoặc terminal khác đang giữ cổng. Bấm nút RESET rồi chạy lại |
| ID sai | Đang nạp nhầm bitstream |
| Có ảnh lệch | Xem `build/arty_timing.txt`, WNS phải không âm |
| Không đạt định thời | `build.tcl` dừng và không tạo bitstream |

Bitstream nằm trong RAM của FPGA nên mất khi rút nguồn, phải nạp lại.

## 2. Chương trình viết số 8×8

```bash
python python/ve_so.py                # mở cửa sổ, chọn cổng COM rồi bấm Kết nối
python python/ve_so.py --port COM5    # nối kit ngay khi mở
```

1. Viết một chữ số bằng chuột hoặc bút cảm ứng ở ô bên trái.
2. Chương trình đổi nét vẽ thành ảnh 8×8, gửi 64 bit xuống kit rồi hiện kết quả. Có thể bấm từng ô 8×8 để sửa.
3. Bấm số đúng ở hàng dưới để lưu mẫu vào `results/chu_viet.csv` và xem tỉ lệ đúng.

Chưa nối kit thì chương trình tính bằng mô hình Python và ghi rõ như vậy. Khi đã nối, chương trình so kit với mô hình ở từng lần viết.
Cần `numpy`, thêm `pyserial` nếu nối kit. `tkinter` có sẵn trong Python trên Windows; trên Ubuntu cài `python3-tk`.
Mẹo viết: số 8 hai vòng rộng, đây là chữ số dễ nhầm nhất.

## 3. Mô phỏng Vivado XSim và huấn luyện

Mở `ip_output/sim_project/bnn_sim.xpr` bằng Vivado 2026.1, chọn Run Simulation > Run Behavioral Simulation. Top: `tb_bnn_ip`. Thêm các tín hiệu start, busy, done, digit, score, cycles, irq vào Wave, chạy restart rồi run all. Có thể mở `bnn_wave.wcfg` để sử dụng cấu hình sóng đã lưu. Log thực nghiệm gốc ghi 100 ảnh, 0 lỗi, PASS, CYCLES = 50, kết thúc tại 66250 ns. Xem dữ liệu sóng gốc và simulate.log ở thư mục xsim của project. Testbench hiện đã bỏ các lệnh dump sóng cũ; logic kiểm thử giữ nguyên, chưa chạy lại XSim sau chỉnh sửa.

Không cần huấn luyện lại để trình diễn. Nếu muốn tạo lại mô hình (sẽ thay trọng số và số liệu, cần tổng hợp lại):
```cmd
python -m pip install numpy scikit-learn pyserial pillow
python python/cv_search.py
python python/train_bnn.py
python python/export_c.py
```

## 4. Dữ liệu và chống overfit

| Bộ UCI | Huấn luyện | Kiểm tra (người viết khác) |
| --- | --- | --- |
| Optical Digits, chữ trên giấy | `data/optdigits.tra`, 3823 ảnh | `load_digits` của scikit-learn, 1797 ảnh |
| Pen-Based Digits, nét bút số | `data/pendigits.tra`, 7494 mẫu, trọng số 0,6 | `data/pendigits.tes`, 3498 mẫu |

- `load_digits` chính là `optdigits.tes`, nên không được trộn vào tập huấn luyện.
- Thêm 300 số 1 tổng hợp vẽ bằng một nét thẳng, vì bộ nét bút hầu như chỉ có số 1 có móc.
- Ảnh được `chuan_hoa()` (nắn thẳng, căn bề rộng) trên PC trước khi nhị phân hóa, cả lúc học lẫn lúc dùng.
- Tham số chọn bằng kiểm định chéo 5 khối trên phần huấn luyện. Hai tập kiểm tra không tham gia chọn mô hình.

Nguồn: E. Alpaydin, C. Kaynak, Optical Recognition of Handwritten Digits, UCI, 1998; E. Alpaydin, F. Alimoglu, Pen-Based Recognition of Handwritten Digits, UCI, 1998.
Các tệp trong `data/` được khôi phục từ bản đã chuẩn hóa trong gói R `PPCI`. Số mẫu mỗi lớp khớp với UCI, phần kiểm tra chữ giấy khớp hoàn toàn với scikit-learn.

## 5. Kết quả

| Mục | Giá trị |
| --- | --- |
| Huấn luyện | 92,9% |
| Kiểm định: chữ giấy / nét bút | 93,5% / 91,0% |
| **Kiểm tra: digits / nét bút** | **91,8% / 89,4%** |
| Vivado XSim RTL IP, 100 ảnh | 0 sai lệch, PASS |
| Độ trễ | 50 chu kỳ |
| Tài nguyên Vivado Implementation (Slice LUT / FF) | IP 372 / 405, toàn mạch Arty 554 / 589 |

## 6. Giới hạn kiểm chứng

- `vivado/build.tcl`, `vivado/program.tcl` chưa được chạy ở chế độ batch; project GUI đã tạo bitstream và chạy trên kit.
- `ve_so.py` đã thử trên kit thật; ảnh minh họa không thay thế phép đo độ chính xác trên mọi lượt vẽ.
- `sw/bnn_board.c` chỉ cần khi dùng MicroBlaze, mới biên dịch thử.

## 7. Cập nhật sau Implementation (Vivado 2026.1)

Project GUI đã Synthesis và Implementation thành công theo ảnh của người thực hành: 554 Slice LUTs (534 logic + 20 memory), 589 registers, WNS 4,488 ns, WHS 0,088 ns, 0 failing endpoints trong báo cáo hiển thị, power 0,072 W (dynamic 0,010 W, confidence Medium). Các số trên là kết quả công cụ chứ chưa phải đo kit. Script build.tcl gốc chưa được xác nhận chạy.

Mã đóng gói riêng trong `vivado/ip_src/` nhúng các từ ROM từ mem/; RTL gốc không đổi. Chạy `vivado/package_ip.tcl` trong phiên Vivado mới để tạo IP repo riêng; `vivado/demo_ip.tcl` tạo Block Design minh họa. Hai script đã chạy trên Vivado 2026.1: IP revision 2, integrity passed; XSim RTL IP 100 mẫu, 0 lỗi, PASS. Block Design chỉ minh họa IP chưa kết nối. Xem HUONG_DAN_TIEP.md ở ngoài thư mục bnn_ip để biết cách chạy và chụp ảnh.

Kết quả kit thật (COM19): digits 1650/1797 (91,82%), 28,8 s; nét bút 3128/3498 (89,42%), 56,0 s. Không lệch mô hình, 50 chu kỳ/mẫu. Log CSV gốc còn lưu tập nét bút; kết quả digits từ tổng kết thực nghiệm. BRAM/DSP = 0, LUT memory = 20 (8 SRL, 12 RAM phân tán).
