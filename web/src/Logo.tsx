// Logo động: tờ hồ sơ có ảnh người, các dòng chữ lần lượt kẻ ra rồi lặp lại (thay cho ảnh GIF, nét ở mọi kích thước).
export function Logo({ size = 36 }: { size?: number }) {
  return (
    <svg className="logo-mark" width={size} height={size} viewBox="0 0 48 48" aria-hidden>
      <g className="lm-paper">
        <rect x="9" y="5" width="30" height="38" rx="3.5" fill="#fff" stroke="#dcdee6" strokeWidth="1.6" />
        <g className="lm-avatar">
          <circle cx="18.5" cy="15" r="3.4" fill="#7c8cf8" />
          <path d="M12.5 24.5c0-3.6 2.7-5.6 6-5.6s6 2 6 5.6Z" fill="#7c8cf8" />
        </g>
        <rect className="lm-line l1" x="13" y="27" width="22" height="1.8" rx=".9" fill="#c9ccd6" />
        <rect className="lm-line l2" x="13" y="30.6" width="22" height="1.8" rx=".9" fill="#c9ccd6" />
        <rect className="lm-line l3" x="13" y="34.2" width="15" height="1.8" rx=".9" fill="#c9ccd6" />
        <rect className="lm-block" x="13" y="37.4" width="22" height="2.6" rx="1.3" fill="#e4e6ec" />
      </g>
    </svg>
  );
}
