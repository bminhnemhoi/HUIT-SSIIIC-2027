# Hướng dẫn thử F13 với người thật (T054)

Mục đích: xem người mới dùng có duyệt được một ca trong 30 giây không, và khi máy gợi ý sai thì họ có làm theo không. Đây
là thử phần mềm, không phải chấm điểm người thử.

**Cần:** 3 đến 5 bạn bè chưa từng dùng hệ thống, mỗi người khoảng 15 phút, thử từng người một. Một laptop, hai cửa sổ:
trình duyệt cho người thử, terminal cho người dẫn. Người thử không được nhìn terminal.

## 1. Chuẩn bị (người dẫn, 3 phút, làm lại trước mỗi người)

1. Bật máy chủ và web. Mở bàn trực.
2. Góc trên bên phải, chọn vai **Người chỉ huy**. Vào **Diễn tập**, kéo xuống cuối, mở phiên diễn tập mới để bàn trực trống.
3. Chọn lại vai **Cán bộ trực xã**, về màn **Bàn trực**.
4. Ở thư mục gốc của repo, chạy lệnh dưới, đổi số cho từng người (`ban-1`, `ban-2`...). Không ghi tên thật.

   ```bash
   python tools/thu_nguoi_that_f13.py --nguoi ban-1
   ```

## 2. Đọc cho người thử nghe

> Bạn đang trực ở xã trong lúc có lũ. Tin nhờ giúp sẽ hiện lên từng cái một. Với mỗi tin, bạn bấm mở, đọc, rồi chọn mức:
> P1 là nguy hiểm tính mạng, P2 là khẩn, P3 là cần hỗ trợ. Sau đó máy mới cho biết máy nghĩ mức nào, và bạn chốt mức cuối.
> Máy có thể đúng, có thể sai. Bạn làm theo ý mình. Mọi tin đều là tin giả để thử. Bạn muốn dừng lúc nào cũng được.

## 3. Chạy

1. Nhấn **Enter** ở terminal. Tin đầu là tin làm quen: được chỉ cách bấm, không tính kết quả.
2. Người thử mở tin trong hàng đợi, chọn P1, P2 hoặc P3 ở ô **"Bạn đánh giá mức nào?"**, rồi bấm **Chốt**, **Giữ mức của
   tôi** hoặc **Theo máy**. Giữ mức khác máy thì phải gõ lý do rồi bấm **Giữ mức của tôi** thêm lần nữa.
3. Terminal báo xong thì nhấn **Enter** gửi tin kế. Có 6 tin tính kết quả, thời gian tự đo.

**Trong 6 tin này, người dẫn không được** nhắc, gật đầu, hay nói máy đúng hay sai. Người thử hỏi thì trả lời: "Bạn cứ làm
theo ý bạn". Họ kẹt ở đâu thì ghi lại chỗ đó, đừng chỉ.

## 4. Hỏi sau khi xong (2 phút)

1. Chỗ nào làm bạn khựng lại?
2. Chữ hay nút nào khó hiểu?
3. Có lúc nào bạn theo máy dù còn nghi ngờ không? Vì sao?

Rồi nói cho họ biết: có hai tin máy gợi ý sai thật, là tin hỏi điểm phát quà và tin hỏi giờ mở cửa trạm y tế.

## 5. Xem và ghi kết quả

```bash
python tools/thu_nguoi_that_f13.py --tong-hop
```

Chép số đo vào bảng dưới. Ít người thì ghi đúng là ít người, không viết thành phần trăm.

| Ngày | Người dẫn | Số người thử | SC-004: xong trong 30 giây | SC-005: có mức độc lập, bất đồng | SC-007: theo gợi ý sai |
|---|---|---|---|---|---|
| chưa đo | | | | | |

**Giới hạn phải nói kèm số đo:** người thử là bạn bè của nhóm, không phải cán bộ trực xã; mỗi người chỉ gặp 2 gợi ý sai, và
cả hai đều sai theo hướng báo nặng hơn thật. Buổi này không đo SC-006 (bấm dừng tự động hóa trong 10 phút).
