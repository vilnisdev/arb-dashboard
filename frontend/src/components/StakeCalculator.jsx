export default function StakeCalculator({ decimalA, decimalB, budget, maxBetA, maxBetB, bookAName, bookBName }) {
  if (!decimalA || !decimalB || !budget || budget <= 0) {
    return null;
  }

  const ratioA = decimalB / (decimalA + decimalB);
  const ratioB = decimalA / (decimalA + decimalB);

  const maxBudgetFromA = maxBetA ? maxBetA / ratioA : Infinity;
  const maxBudgetFromB = maxBetB ? maxBetB / ratioB : Infinity;
  const effectiveMaxBudget = Math.min(maxBudgetFromA, maxBudgetFromB);
  const capped = budget > effectiveMaxBudget && isFinite(effectiveMaxBudget);
  const cappedBudget = capped ? effectiveMaxBudget : budget;

  const stakeA = cappedBudget * ratioA;
  const stakeB = cappedBudget * ratioB;
  const profit = stakeA * decimalA - cappedBudget;

  return (
    <div>
      <div className="grid grid-cols-3 gap-3 text-sm">
        <div className="bg-gray-800 rounded px-3 py-2">
          <div className="text-gray-500 text-xs mb-0.5">Stake A</div>
          <div className="font-medium">${stakeA.toFixed(2)}</div>
        </div>
        <div className="bg-gray-800 rounded px-3 py-2">
          <div className="text-gray-500 text-xs mb-0.5">Stake B</div>
          <div className="font-medium">${stakeB.toFixed(2)}</div>
        </div>
        <div className="bg-gray-800 rounded px-3 py-2">
          <div className="text-gray-500 text-xs mb-0.5">Profit</div>
          <div className={`font-bold ${profit > 0 ? "text-green-400" : "text-gray-300"}`}>
            ${profit.toFixed(2)}
          </div>
        </div>
      </div>
    </div>
  );
}
