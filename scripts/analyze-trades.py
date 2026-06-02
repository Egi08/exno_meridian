#!/usr/bin/env python3
"""
Meridian Trade Analyzer - Auto-improve after each trade
Monitors lessons.json for new closed trades and outputs analysis.
"""

import json
import os
import sys
from datetime import datetime, timezone

LESSONS_FILE = "/root/meridian/lessons.json"
CONFIG_FILE = "/root/meridian/user-config.json"
LAST_TRADE_FILE = "/root/meridian/.last_analyzed_trade"

def load_json(path):
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except:
        return {}

def get_last_analyzed():
    try:
        with open(LAST_TRADE_FILE, 'r') as f:
            return f.read().strip()
    except:
        return ""

def save_last_analyzed(trade_id):
    with open(LAST_TRADE_FILE, 'w') as f:
        f.write(trade_id)

def analyze_trade(trade, all_trades, config):
    """Analyze a single trade and generate recommendations."""
    
    pool_name = trade.get('pool_name', 'Unknown')
    pnl_usd = trade.get('pnl_usd', 0)
    pnl_pct = trade.get('pnl_pct', 0)
    close_reason = trade.get('close_reason', '')
    minutes_held = trade.get('minutes_held', 0)
    minutes_in_range = trade.get('minutes_in_range', 0)
    volatility = trade.get('volatility', 0)
    amount_sol = trade.get('amount_sol', 0)
    fees_earned_usd = trade.get('fees_earned_usd', 0)
    
    # Calculate win/loss stats
    wins = [t for t in all_trades if t.get('pnl_usd', 0) > 0]
    losses = [t for t in all_trades if t.get('pnl_usd', 0) <= 0]
    win_rate = len(wins) / len(all_trades) * 100 if all_trades else 0
    
    avg_win = sum(t.get('pnl_usd', 0) for t in wins) / len(wins) if wins else 0
    avg_loss = sum(t.get('pnl_usd', 0) for t in losses) / len(losses) if losses else 0
    
    # Analysis
    issues = []
    recommendations = []
    
    # 1. Check close reason patterns
    if "Low yield" in close_reason:
        issues.append(f"LOW YIELD: Close karena fee/TVL rendah")
        # Check if we closed too early
        if minutes_held < 120:
            issues.append(f"  → Close terlalu cepat ({minutes_held}m)")
            recommendations.append("Naikkan minAgeBeforeYieldCheck")
    
    if "Out of range" in close_reason:
        issues.append(f"OOR: Harga keluar range")
        if pnl_pct < 0:
            issues.append(f"  → OOR saat rugi ({pnl_pct:.2f}%)")
            recommendations.append("Persempit bin range atau kurangi OOR wait")
    
    if "stop loss" in close_reason.lower():
        issues.append(f"STOP LOSS: Terkena SL")
        if pnl_pct < -10:
            issues.append(f"  → Rugi besar ({pnl_pct:.2f}%)")
            recommendations.append("Persempit SL atau pilih pool kurang volatile")
    
    # 2. Check PnL patterns
    if pnl_pct > 5 and "take profit" not in close_reason.lower():
        issues.append(f"MISSING TP: Profit {pnl_pct:.2f}% tapi bukan TP exit")
        recommendations.append("TP mungkin terlalu tinggi")
    
    # 3. Check fee efficiency
    fee_ratio = fees_earned_usd / abs(pnl_usd) if pnl_usd != 0 else 0
    if fee_ratio > 0.5 and pnl_usd < 0:
        issues.append(f"FEE SAVED: Fee ${fees_earned_usd:.2f} offset rugi harga")
        recommendations.append("Fee bagus, pertahankan pool seperti ini")
    
    # 4. Check time efficiency
    if minutes_held > 0:
        pnl_per_hour = (pnl_usd / amount_sol / 76.88) / (minutes_held / 60) * 100
        if pnl_per_hour < 0:
            issues.append(f"TIME LOSS: Rugi per jam: {pnl_per_hour:.2f}%")
            recommendations.append("Close lebih cepat untuk pool rugi")
    
    # 5. Generate output
    output = []
    output.append(f"{'='*50}")
    output.append(f"TRADE ANALYSIS: {pool_name}")
    output.append(f"{'='*50}")
    output.append(f"")
    output.append(f"HASIL:")
    output.append(f"  PnL: ${pnl_usd:.2f} ({pnl_pct:.2f}%)")
    output.append(f"  Fee: ${fees_earned_usd:.4f}")
    output.append(f"  Hold: {minutes_held}m (in range: {minutes_in_range}m)")
    output.append(f"  Close: {close_reason}")
    output.append(f"")
    
    if issues:
        output.append(f"MASALAH:")
        for issue in issues:
            output.append(f"  ⚠️ {issue}")
        output.append(f"")
    
    if recommendations:
        output.append(f"REKOMENDASI:")
        for rec in recommendations:
            output.append(f"  → {rec}")
        output.append(f"")
    
    # Overall stats
    output.append(f"STATISTIK KESELURUHAN:")
    output.append(f"  Total trades: {len(all_trades)}")
    output.append(f"  Win rate: {win_rate:.1f}%")
    output.append(f"  Avg win: ${avg_win:.2f}")
    output.append(f"  Avg loss: ${avg_loss:.2f}")
    output.append(f"  Total PnL: ${sum(t.get('pnl_usd', 0) for t in all_trades):.2f}")
    output.append(f"")
    
    # Specific improvements based on patterns
    output.append(f"OPTIMASI BERDASARKAN DATA:")
    output.append(f"")
    
    if len(all_trades) >= 3:
        # Check if we need to adjust TP/SL
        if win_rate < 40:
            output.append(f"  ⚠️ Win rate rendah ({win_rate:.1f}%)")
            output.append(f"     → Turunkan TP atau persempit SL")
            output.append(f"     → Atau perketat filter screening")
        
        if avg_loss < -0.5:
            output.append(f"  ⚠️ Avg loss besar (${avg_loss:.2f})")
            output.append(f"     → Persempit SL ke -10% atau -12%")
        
        if avg_win < 0.1 and avg_win > 0:
            output.append(f"  ⚠️ Avg win kecil (${avg_win:.2f})")
            output.append(f"     → Naikkan TP atau kurangi slippage")
    
    output.append(f"")
    output.append(f"{'='*50}")
    
    return "\n".join(output)


def main():
    lessons = load_json(LESSONS_FILE)
    config = load_json(CONFIG_FILE)
    
    trades = lessons.get('performance', [])
    if not trades:
        print("NO_TRADES")
        return
    
    # Get latest trade
    latest_trade = trades[-1]
    trade_id = f"{latest_trade.get('pool_name', '')}_{latest_trade.get('recorded_at', '')}"
    
    # Check if already analyzed
    last_analyzed = get_last_analyzed()
    if trade_id == last_analyzed:
        print("NO_NEW_TRADES")
        return
    
    # Analyze
    analysis = analyze_trade(latest_trade, trades, config)
    print(analysis)
    
    # Save as analyzed
    save_last_analyzed(trade_id)


if __name__ == "__main__":
    main()
