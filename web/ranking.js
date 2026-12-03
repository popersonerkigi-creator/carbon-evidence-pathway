"use strict";

function setupRankingReference() {
  const details = document.querySelector("#case-thresholds");
  const form = details.querySelector("form");
  const scenario = form.querySelector("select");
  const [low, high] = form.querySelectorAll("input");
  const answer = form.querySelector("[role=status]");
  const cases = Array.from(details.querySelectorAll("tbody tr"), row => {
    const [name, parameter, printed, below, above] = Array.from(row.cells, cell => cell.textContent);
    return {name, parameter, threshold:parseFloat(printed), percent:printed.endsWith("%"), below, above};
  });

  for (const [index, item] of cases.entries()) {
    const option = new Option(item.name + " · " + item.parameter + (item.percent ? " · %" : " · COP"), String(index));
    scenario.add(option);
  }
  function selectScenario() {
    const item = cases[scenario.selectedIndex];
    for (const field of [low, high]) {
      field.value = "";
      field.min = "0";
      if (item.percent) field.max = "100";
      else field.removeAttribute("max");
    }
    answer.replaceChildren();
  }
  function show(...parts) {
    answer.replaceChildren();
    for (const text of parts) {
      const span = document.createElement("span");
      span.textContent = text;
      answer.append(span);
    }
    Language.render(answer);
  }
  form.addEventListener("input", () => answer.replaceChildren());
  scenario.addEventListener("change",selectScenario);
  form.addEventListener("submit",event => {
    event.preventDefault();
    const item = cases[scenario.selectedIndex];
    const lower = low.valueAsNumber, upper = high.valueAsNumber;
    if (lower > upper) return show("参数上限应大于或等于下限。");
    if (!item.percent && lower <= 0) return show("此场景需要大于零的热泵季节性能系数。");
    if (lower < item.threshold && upper > item.threshold)
      return show("区间跨过临界值，两项措施的优先顺序会随参数取值改变。优先核实这个参数。");
    if (lower === item.threshold || upper === item.threshold)
      return show("区间触及临界值，两项措施在该点的净减碳量近似相等。");
    show("所给区间内优先方案"," · ",upper < item.threshold ? item.below : item.above);
  });
  document.querySelector("#case-link").addEventListener("click", () => { details.open = true; });
  selectScenario();
}
