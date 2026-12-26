window.DEX = window.DEX || {};
window.DEX.parseToolCalls = function(text) {
  const re = /```dex\s*([\s\S]*?)```/g;
  const out = [];
  let m;
  while ((m = re.exec(text)) !== null) {
    try { out.push(JSON.parse(m[1].trim())); } catch (e) {}
  }
  return out;
};
