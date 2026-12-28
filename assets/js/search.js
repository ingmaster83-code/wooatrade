/* 가벼운 이름 검색: 첫 입력 때 /assets/search.json([이름, 설명, 주소]) 을 읽는다 */
(function () {
  var input = document.getElementById('q'), list = document.getElementById('q-results');
  if (!input || !list) return;
  var data = null, loading = null;
  function norm(s) { return s.toLowerCase().replace(/[\s()\[\]·.,-]/g, ''); }
  function load() {
    if (!loading) loading = fetch('/assets/search.json').then(function (r) { return r.json(); }).then(function (d) {
      data = d.map(function (x) { return [norm(x[0] + ' ' + (x[3] || '')), x]; });
    });
    return loading;
  }
  function render() {
    var q = norm(input.value);
    list.innerHTML = '';
    if (!q || !data) return;
    var head = [], rest = [];
    for (var i = 0; i < data.length && head.length < 30; i++) {
      var p = data[i][0].indexOf(q);
      if (p === 0) head.push(data[i][1]); else if (p > 0 && rest.length < 30) rest.push(data[i][1]);
    }
    head.concat(rest).slice(0, 30).forEach(function (x) {
      var li = document.createElement('li'), a = document.createElement('a'), s = document.createElement('small');
      a.href = x[2]; a.textContent = x[0]; s.textContent = x[1]; a.appendChild(s); li.appendChild(a); list.appendChild(li);
    });
    if (!list.children.length) { var none = document.createElement('li'); none.textContent = '검색 결과가 없습니다.'; list.appendChild(none); }
  }
  input.addEventListener('focus', load);
  input.addEventListener('input', function () { load().then(render); });
})();
