export const bandColors = {
  safe: "#48b586",
  borderline: "#ffb347",
  toxic: "#e85d75",
};

export function videoBandColor(score) {
  if (score < 0.25) return bandColors.safe;
  if (score < 0.5) return "#7bc8f6";
  if (score < 0.75) return bandColors.borderline;
  return bandColors.toxic;
}

export function formatNumber(n) {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k`;
  return n.toString();
}
