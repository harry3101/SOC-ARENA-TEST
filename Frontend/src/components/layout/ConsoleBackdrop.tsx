/**
 * Purely presentational backdrop shared by the participant and ops consoles.
 * It renders no controls and only supplies the fixed reference image plus the
 * atmospheric scrim required by the frosted-glass theme.
 */
export function ConsoleBackdrop() {
  return (
    <>
      <div className="console-backdrop" aria-hidden="true">
        <img
          className="console-backdrop__image"
          src="/soc-arena-bg.png"
          alt=""
          decoding="async"
        />
      </div>
      <div className="console-backdrop-scrim" aria-hidden="true" />
    </>
  );
}
