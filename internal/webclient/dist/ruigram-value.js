// The local ledger's initial price and estimate can diverge after resale.
function russian() {
  return /^ru(?:-|$)/i.test(document.documentElement.lang);
}

export function ruiGramEstimateNote() {
  return russian()
    ? 'Условная оценка внутри RuiGram. Подарки и Stars нельзя обменять на деньги, Telegram Stars или TON.'
    : 'Estimated value in RuiGram only. Gifts and Stars cannot be redeemed for money, Telegram Stars or TON.';
}

export function ruiGramGiftPrice(value, formatted) {
  const box = document.createElement('span');
  box.dir = 'ltr';
  box.className = 'ruigram-gift-price';
  box.title = ruiGramEstimateNote();
  const amount = String(value.initial_sale_stars ?? '');
  if (/^[1-9][0-9]*$/.test(amount)) {
    const original = document.createElement('strong');
    original.style.whiteSpace = 'nowrap';
    original.style.fontWeight = '600';
    original.title = russian() ? 'Начальная цена в RuiGram Stars' : 'Initial price in RuiGram Stars';
    const star = document.createElement('span');
    star.style.color = '#df9700';
    star.textContent = '★';
    original.append(star, ' ', BigInt(amount).toLocaleString(russian() ? 'ru' : 'en'));
    box.append(original, ' · ');
  }
  box.append('≈', formatted);
  return box;
}
