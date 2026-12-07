// 페이지의 모든 AdSense 슬롯을 채웁니다. 게시자 ID를 설정하기 전에는 아무것도 하지 않습니다.
(function () {
  var slots = document.querySelectorAll('ins.adsbygoogle');
  if (!slots.length || slots[0].getAttribute('data-ad-client').indexOf('XXXX') !== -1) return;
  slots.forEach(function () {
    try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch (e) { /* 광고 차단기 등 */ }
  });
})();
