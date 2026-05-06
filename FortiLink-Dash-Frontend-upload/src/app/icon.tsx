import { ImageResponse } from 'next/og';

export const size = { width: 32, height: 32 };
export const contentType = 'image/png';

export default function Icon() {
  return new ImageResponse(
    (
      <div
        style={{
          width: '100%',
          height: '100%',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: 'linear-gradient(145deg, hsl(205, 14%, 12%) 0%, hsl(205, 14%, 8%) 100%)',
          borderRadius: 8,
          border: '2px solid hsl(221, 94%, 54%)',
          color: 'hsl(221, 94%, 58%)',
          fontSize: 13,
          fontWeight: 700,
          fontFamily:
            'ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
          letterSpacing: '-0.04em',
        }}
      >
        FL
      </div>
    ),
    { ...size },
  );
}
