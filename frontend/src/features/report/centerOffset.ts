/**
 * 스크롤 컨테이너 안에서 target 을 세로 중앙에 오도록 하는 scrollTop 값.
 * targetTop / containerTop 은 같은 offsetParent 기준 좌표여야 한다.
 */
export function centerOffset(
  targetTop: number,
  containerTop: number,
  containerHeight: number,
  targetHeight: number,
): number {
  return targetTop - containerTop - (containerHeight - targetHeight) / 2;
}
