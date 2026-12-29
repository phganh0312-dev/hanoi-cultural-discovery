import "./MintBlob.css";

function MintBlob({ className, label = "Mint Blob, cục bông xanh mint", animated = false }) {
  const classes = ["mint-blob", animated && "mint-blob--animated", className]
    .filter(Boolean)
    .join(" ");

  return (
    <svg
      className={classes}
      viewBox="0 0 120 120"
      role="img"
      aria-label={label}
      xmlns="http://www.w3.org/2000/svg"
    >
      <g className="mint-blob__idle" strokeLinecap="round" strokeLinejoin="round">
        <path
          className="mint-blob__body"
          d="M60 8c-10 0-17 4-24 10-12 1-21 10-23 21-7 7-9 17-6 26-3 11 2 22 11 28 5 11 16 17 28 16 9 6 21 5 29-1 12 2 23-5 26-16 9-7 11-18 6-27 4-10 1-21-7-27-2-12-12-20-23-20C72 11 66 8 60 8Z"
          fill="#A8DCCB"
          stroke="#76BBA7"
          strokeWidth="2.8"
        />

        <g className="mint-blob__eye" transform="translate(43 53)">
          <circle r="4.6" fill="#354C46" />
          <circle cx="-1.5" cy="-1.7" r="1.75" fill="#FFFFFF" />
        </g>
        <g className="mint-blob__eye mint-blob__eye--second" transform="translate(77 53)">
          <circle r="4.6" fill="#354C46" />
          <circle cx="-1.5" cy="-1.7" r="1.75" fill="#FFFFFF" />
        </g>

        <ellipse cx="29" cy="70" rx="6.2" ry="3.8" fill="#F3A9AD" />
        <ellipse cx="91" cy="70" rx="6.2" ry="3.8" fill="#F3A9AD" />
        <path d="M53 70q7 7 14 0" fill="none" stroke="#354C46" strokeWidth="2.6" />
      </g>
    </svg>
  );
}

export default MintBlob;
