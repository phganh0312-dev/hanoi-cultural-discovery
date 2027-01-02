const tag = (Tag_id, Name, Tag_group) => ({ Tag_id, Name, Tag_group });

const tags = {
  T0001: tag("T0001", "Lịch sử", "Chủ đề"),
  T0002: tag("T0002", "Văn hóa", "Chủ đề"),
  T0003: tag("T0003", "Kiến trúc", "Chủ đề"),
  T0004: tag("T0004", "Hà Nội xưa", "Đặc trưng"),
  T0005: tag("T0005", "Hoài niệm", "Đặc trưng"),
  T0006: tag("T0006", "Tham quan", "Hoạt động"),
  T0007: tag("T0007", "Yên tĩnh", "Không khí"),
  T0011: tag("T0011", "Cổ kính", "Không khí"),
  T0012: tag("T0012", "Ấm cúng", "Không khí"),
  T0013: tag("T0013", "Nghệ thuật", "Chủ đề"),
  T0014: tag("T0014", "Điện ảnh", "Chủ đề"),
  T0015: tag("T0015", "Giải trí", "Chủ đề"),
  T0017: tag("T0017", "Phim tài liệu", "Chủ đề"),
  T0018: tag("T0018", "Cộng đồng", "Đặc trưng"),
  T0019: tag("T0019", "Xiếc", "Chủ đề"),
  T0020: tag("T0020", "Chèo", "Chủ đề"),
  T0021: tag("T0021", "Sân khấu", "Chủ đề"),
  T0022: tag("T0022", "Truyền thống", "Đặc trưng"),
  T0023: tag("T0023", "Ca trù", "Chủ đề"),
  T0024: tag("T0024", "Âm nhạc", "Chủ đề"),
  T0025: tag("T0025", "Di sản", "Văn hóa"),
  T0033: tag("T0033", "Làng nghề truyền thống", "Văn hóa"),
  T0034: tag("T0034", "Độc bản", "Đặc trưng"),
  T0035: tag("T0035", "Thủ công", "Lĩnh vực"),
  T0041: tag("T0041", "Gợi cảm hứng", "Cảm nhận"),
  T0042: tag("T0042", "Gốm", "Lĩnh vực"),
  T0050: tag("T0050", "Sôi động", "Không khí"),
  T0059: tag("T0059", "Dân tộc học", "Chủ đề"),
  T0073: tag("T0073", "Nghệ thuật chạm khắc", "Nghệ thuật"),
  T0079: tag("T0079", "Thăng Long Tứ Trấn", "Di sản văn hóa"),
  T0080: tag("T0080", "Truyền thuyết", "Văn hóa"),
};

export const DEMO_CATEGORIES = [
  { Category_id: "C001", Name: "Nơi thờ tự" },
  { Category_id: "C003", Name: "Phim ảnh" },
  { Category_id: "C004", Name: "Nhà hát/sân khấu" },
  { Category_id: "C006", Name: "Nghề truyền thống" },
  { Category_id: "C007", Name: "Bảo tàng" },
];

const categoryNames = new Map(
  DEMO_CATEGORIES.map(({ Category_id, Name }) => [Category_id, Name]),
);

const place = (record) => ({
  ...record,
  Category_name: categoryNames.get(record.Category_id) ?? "",
  Image_url: null,
  Information_page: null,
  Phone: null,
  Tags: record.tagIds.map((tagId) => tags[tagId]).filter(Boolean),
});

// These public place/event examples mirror database/seed_demo.sql. Images are
// omitted because that seed does not include place image URLs.
export const DEMO_PLACES = [
  place({
    Place_id: "P0001",
    Name: "Văn Miếu Quốc Tử Giám",
    Category_id: "C001",
    Address: "58 Quốc Tử Giám",
    Ward: "Văn Miếu-Quốc Tử Giám",
    Latitude: 21.0283277816778,
    Longitude: 105.835647738002,
    Min_price: 0,
    Max_price: 70,
    Open_time: "08:00:00",
    Close_time: "17:00:00",
    Opening_days: "Tất cả các ngày trong tuần",
    Description: "Ngôi đền Nho giáo có khoảng sân tươi đẹp, bàn thờ và đền thờ lớn, cùng cổng chính đồ sộ.",
    tagIds: ["T0001", "T0002", "T0003", "T0004", "T0005", "T0006", "T0007"],
  }),
  place({
    Place_id: "P0003",
    Name: "Hãng phim Tài liệu và Khoa học Trung ương",
    Category_id: "C003",
    Address: "465 Hoàng Hoa Thám",
    Ward: "Ngọc Hà",
    Latitude: 21.0438703198352,
    Longitude: 105.813128109166,
    Min_price: 0,
    Max_price: 0,
    Open_time: null,
    Close_time: null,
    Opening_days: "Thứ 2 - Thứ 7 hàng tuần",
    Description: "Đơn vị sản xuất và lưu trữ phim tài liệu, phim khoa học Việt Nam, gắn với lịch sử, văn hóa và đời sống.",
    tagIds: ["T0013", "T0014", "T0017"],
  }),
  place({
    Place_id: "P0004",
    Name: "Rạp xiếc trung ương",
    Category_id: "C004",
    Address: "67-69 Trần Nhân Tông",
    Ward: "Nguyễn Du",
    Latitude: 21.0170253882563,
    Longitude: 105.842347893822,
    Min_price: 150,
    Max_price: 200,
    Open_time: "08:00:00",
    Close_time: "21:00:00",
    Opening_days: "Tất cả các ngày trong tuần",
    Description: "Rạp xiếc truyền thống lâu đời, nơi biểu diễn các tiết mục xiếc và nhào lộn.",
    tagIds: ["T0013", "T0015", "T0018", "T0019"],
  }),
  place({
    Place_id: "P0005",
    Name: "Rạp Đại Nam",
    Category_id: "C004",
    Address: "89 Phố Huế",
    Ward: "Hai Bà Trưng",
    Latitude: 21.0165755133979,
    Longitude: 105.851618551494,
    Min_price: 199,
    Max_price: 299,
    Open_time: null,
    Close_time: null,
    Opening_days: "Tất cả các ngày trong tuần",
    Description: "Không gian biểu diễn nghệ thuật tại Hà Nội, nổi bật với các chương trình chèo và sân khấu truyền thống.",
    tagIds: ["T0013", "T0018", "T0020", "T0021", "T0022"],
  }),
  place({
    Place_id: "P0006",
    Name: "Nhà hát Ca trù Bích Câu",
    Category_id: "C004",
    Address: "14 Cát Linh",
    Ward: "Ô Chợ Dừa",
    Latitude: 21.0289196950343,
    Longitude: 105.832573409166,
    Min_price: 0,
    Max_price: 0,
    Open_time: null,
    Close_time: null,
    Opening_days: "Tất cả các ngày trong tuần",
    Description: "Không gian biểu diễn và trải nghiệm ca trù, gìn giữ di sản âm nhạc truyền thống và kết nối công chúng trẻ với nghệ thuật dân tộc.",
    tagIds: ["T0001", "T0022", "T0023", "T0024", "T0025"],
  }),
  place({
    Place_id: "P0009",
    Name: "Nhà hát Ca múa nhạc Thăng Long",
    Category_id: "C004",
    Address: "31 Lương Văn Can",
    Ward: "Hoàn Kiếm",
    Latitude: 21.0333537905613,
    Longitude: 105.850403753346,
    Min_price: null,
    Max_price: null,
    Open_time: null,
    Close_time: null,
    Opening_days: "Tất cả các ngày trong tuần",
    Description: "Nhà hát biểu diễn, sưu tầm, bảo tồn và phát triển nghệ thuật ca, múa, nhạc Thăng Long – Hà Nội.",
    tagIds: ["T0013", "T0021", "T0022", "T0024"],
  }),
  place({
    Place_id: "P0011",
    Name: "Làng gốm Bát Tràng",
    Category_id: "C006",
    Address: "Thôn Bát Tràng",
    Ward: "Bát Tràng",
    Latitude: 20.9749119825091,
    Longitude: 105.913389595672,
    Min_price: 0,
    Max_price: 0,
    Open_time: "08:30:00",
    Close_time: "18:00:00",
    Opening_days: "Tất cả các ngày trong tuần",
    Description: "Làng nghề gốm truyền thống, nơi lưu giữ nghề làm gốm lâu đời và có hoạt động tham quan, mua sắm, trải nghiệm làm gốm.",
    tagIds: ["T0012", "T0033", "T0034", "T0035", "T0042"],
  }),
  place({
    Place_id: "P0020",
    Name: "Bảo tàng dân tộc học Việt Nam",
    Category_id: "C007",
    Address: "1 Nguyễn Văn Huyên",
    Ward: "Nghĩa Đô",
    Latitude: 21.0405124103798,
    Longitude: 105.798713938002,
    Min_price: 0,
    Max_price: 40,
    Open_time: "08:30:00",
    Close_time: "17:30:00",
    Opening_days: "Từ Thứ Ba đến Chủ Nhật hàng tuần",
    Description: "Bảo tàng giới thiệu đời sống, văn hóa và phong tục của các dân tộc Việt Nam qua hiện vật, kiến trúc dân gian và hoạt động trải nghiệm.",
    tagIds: ["T0002", "T0003", "T0022", "T0041", "T0050", "T0059"],
  }),
  place({
    Place_id: "P0030",
    Name: "Đền Quán Thánh",
    Category_id: "C001",
    Address: "190 Quán Thánh",
    Ward: "Ba Đình",
    Latitude: 21.043335926591,
    Longitude: 105.836328023104,
    Min_price: 0,
    Max_price: 10,
    Open_time: "08:00:00",
    Close_time: "17:00:00",
    Opening_days: "Tất cả các ngày trong tuần",
    Description: "Một trong Thăng Long Tứ Trấn, nổi bật với kiến trúc truyền thống và pho tượng đồng Trấn Vũ được đúc năm 1677.",
    tagIds: ["T0003", "T0005", "T0011", "T0079", "T0080"],
  }),
  place({
    Place_id: "P0033",
    Name: "Đền Bạch Mã",
    Category_id: "C001",
    Address: "76 Hàng Buồm",
    Ward: "Hoàn Kiếm",
    Latitude: 21.0359528155937,
    Longitude: 105.851104955198,
    Min_price: null,
    Max_price: null,
    Open_time: "09:00:00",
    Close_time: "17:30:00",
    Opening_days: "Từ Thứ Ba đến Chủ Nhật hàng tuần",
    Description: "Đền cổ trong khu phố cổ Hà Nội, gắn với Thăng Long Tứ Trấn, kiến trúc truyền thống và các cấu kiện gỗ chạm khắc.",
    tagIds: ["T0003", "T0006", "T0007", "T0073", "T0079"],
  }),
];

export const DEMO_TAGS = [...new Map(
  DEMO_PLACES.flatMap((item) => item.Tags).map((item) => [item.Tag_id, item]),
).values()].sort((left, right) => left.Tag_id.localeCompare(right.Tag_id));

export const DEMO_EVENTS = [
  { Event_id: "E0001", Place_id: "P0001", Name: "Tour đêm Văn Miếu", Event_type: "Hoạt động văn hóa", Description: "Trải nghiệm tham quan Văn Miếu – Quốc Tử Giám vào buổi tối, khám phá không gian di tích, lịch sử và văn hóa.", Min_price: 199, Max_price: 399 },
  { Event_id: "E0002", Place_id: "P0001", Name: "Ngàn năm di sản", Event_type: "Triển lãm", Description: "Triển lãm giới thiệu và khám phá các giá trị di sản qua không gian nghệ thuật.", Min_price: 0, Max_price: 0 },
  { Event_id: "E0003", Place_id: "P0003", Name: "Liên hoan phim tài liệu Châu Âu - Việt Nam lần thứ 16", Event_type: "Liên hoan phim", Description: "Các tác phẩm phim tài liệu của Việt Nam và châu Âu, với hoạt động giao lưu văn hóa và điện ảnh.", Min_price: 0, Max_price: 0 },
  { Event_id: "E0004", Place_id: "P0004", Name: "Sơn Thần Thủy Quái", Event_type: "Xiếc", Description: "Chương trình nghệ thuật lấy cảm hứng từ truyền thuyết Sơn Tinh – Thủy Tinh, kết hợp xiếc, ảo thuật, âm nhạc và ánh sáng.", Min_price: 150, Max_price: 200 },
  { Event_id: "E0005", Place_id: "P0005", Name: "Liên hoan Sân khấu Hà Nội mở rộng 2026", Event_type: "Liên hoan sân khấu nghệ thuật", Description: "Sự kiện quy tụ các đoàn nghệ thuật và nhiều vở diễn sân khấu.", Min_price: null, Max_price: null },
  { Event_id: "E0006", Place_id: "P0006", Name: "Lớp học Ca trù", Event_type: "Lớp học nghệ thuật", Description: "Tìm hiểu và thực hành kiến thức cơ bản về nghệ thuật ca trù.", Min_price: 0, Max_price: 0 },
  { Event_id: "E0007", Place_id: "P0009", Name: "When Two Waves Meet", Event_type: "Biểu diễn nghệ thuật", Description: "Một cuộc gặp của những dòng chảy nghệ thuật.", Min_price: null, Max_price: null },
  { Event_id: "E0008", Place_id: "P0011", Name: "Chương trình nghệ thuật Thanh âm Gốm", Event_type: "Biểu diễn nghệ thuật", Description: "Chương trình kết hợp âm nhạc, múa, xiếc và trình diễn đương đại, kể câu chuyện nghề gốm Bát Tràng.", Min_price: null, Max_price: null },
];

const schedule = (Schedule_id, Event_id, fields) => ({ Schedule_id, Event_id, ...fields });

export const DEMO_EVENT_SCHEDULES = [
  schedule("ES001", "E0001", { Day_of_week: "Thứ Tư", Start_time: "18:00:00", End_time: "22:00:00", Start_date: null, End_date: null }),
  schedule("ES002", "E0001", { Day_of_week: "Thứ Bảy", Start_time: "18:00:00", End_time: "22:00:00", Start_date: null, End_date: null }),
  schedule("ES003", "E0001", { Day_of_week: "Chủ Nhật", Start_time: "18:00:00", End_time: "22:00:00", Start_date: null, End_date: null }),
  schedule("ES004", "E0002", { Day_of_week: null, Start_time: "08:00:00", End_time: "17:00:00", Start_date: "2026-08-08", End_date: "2026-09-25" }),
  schedule("ES005", "E0003", { Day_of_week: null, Start_time: "08:00:00", End_time: "22:00:00", Start_date: "2026-09-18", End_date: "2026-09-26" }),
  schedule("ES006", "E0004", { Day_of_week: null, Start_time: "08:30:00", End_time: "21:00:00", Start_date: "2026-09-25", End_date: "2026-10-04" }),
  schedule("ES007", "E0005", { Day_of_week: null, Start_time: null, End_time: null, Start_date: "2026-09-03", End_date: "2026-09-13" }),
  schedule("ES008", "E0006", { Day_of_week: "Thứ Bảy", Start_time: "14:00:00", End_time: "16:30:00", Start_date: null, End_date: null }),
  schedule("ES009", "E0007", { Day_of_week: "Thứ Sáu", Start_time: "20:00:00", End_time: null, Start_date: "2026-10-02", End_date: "2026-10-02" }),
  schedule("ES010", "E0008", { Day_of_week: null, Start_time: "19:30:00", End_time: null, Start_date: "2026-09-19", End_date: "2026-09-20" }),
];

function normalizeText(value) {
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/gi, "d")
    .toLocaleLowerCase("vi");
}

export function getDemoPlaces(filters = {}) {
  const keyword = normalizeText(filters.keyword).trim();
  return DEMO_PLACES.filter((item) => {
    if (filters.categoryId && item.Category_id !== filters.categoryId) return false;
    if (filters.tagId && !item.Tags.some((itemTag) => itemTag.Tag_id === filters.tagId)) return false;
    if (filters.ward && !normalizeText(item.Ward).includes(normalizeText(filters.ward).trim())) return false;
    if (!keyword) return true;
    const searchable = [
      item.Name,
      item.Address,
      item.Ward,
      item.Description,
      item.Category_name,
      ...item.Tags.flatMap((itemTag) => [itemTag.Name, itemTag.Tag_group]),
    ].map(normalizeText).join(" ");
    return searchable.includes(keyword);
  });
}

export function getDemoPlaceTags(placeId) {
  return DEMO_PLACES.find((item) => item.Place_id === String(placeId))?.Tags ?? [];
}

export function getDemoEventSchedules(eventId) {
  return DEMO_EVENT_SCHEDULES.filter((item) => item.Event_id === String(eventId));
}
