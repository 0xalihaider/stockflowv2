#!/usr/bin/env python3
"""loom_calc.py - worked-example checker for the loom-management-expert skill.

Every numbered formula in references/06-formula-reference.md (LF-01 ... LF-40)
is implemented here, and every worked example in the skill is asserted.

Run:  python3 -I loom_calc.py          -> prints each example, ends with ALL CHECKS PASSED
Use:  import the functions to compute a different cloth (all inputs are explicit).

Floats are used because this is a teaching/checking tool. A production ERP must
store stock and money as exact decimals (see references/08-erp-rules-and-edge-cases.md).
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------- constants (exact where defined)
YD_PER_M = 1 / 0.9144            # 1 yd = 0.9144 m exactly  -> 1.093613 yd per m
IN_PER_M = 1 / 0.0254            # 1 in = 25.4 mm exactly   -> 39.3701 in per m
G_PER_LB = 453.59237             # 1 lb = 453.59237 g exactly
HANK_YD = 840                    # cotton hank (Ne system)
TEX_PER_NE = 590.5               # tex = 590.5 / Ne  (590.54 when unrounded)


# ---------------------------------------------------------------- yarn count (LF-01..LF-03)
def ne_to_tex(ne): return TEX_PER_NE / ne
def tex_to_ne(tex): return TEX_PER_NE / tex
def ne_to_nm(ne): return ne * 1.6934          # Nm = 1.693 x Ne
def ne_to_denier(ne): return 5315 / ne        # denier = 5315 / Ne
def denier_to_ne(d): return 5315 / d
def tex_to_denier(t): return t * 9


def yarn_weight_lb_from_length_yd(length_yd, ne):
    """LF-03 indirect count: weight (lb) = length (yd) / (840 x Ne)."""
    return length_yd / (HANK_YD * ne)


def yarn_weight_kg_from_length_m(length_m, tex):
    """LF-03 direct count: weight (kg) = length (m) x tex / 1,000,000."""
    return length_m * tex / 1_000_000


# ---------------------------------------------------------------- bags (LF-04, LF-05)
def net_weight(gross, tare_per_bag, bags):
    return gross - tare_per_bag * bags


def conditioned_weight(oven_dry_weight, regain_pct):
    """LF-05: commercial (invoice) weight = oven-dry weight x (1 + commercial regain)."""
    return oven_dry_weight * (1 + regain_pct / 100)


# ---------------------------------------------------------------- construction (LF-06..LF-12)
def total_ends(epi, width_in, selvedge_ends=0):
    return epi * width_in + selvedge_ends


def reed_width(cloth_width_in, weft_crimp_pct):
    return cloth_width_in * (1 + weft_crimp_pct / 100)


def reed_count_dpi(ends, reed_width_in, ends_per_dent):
    return ends / (reed_width_in * ends_per_dent)


def crimp_pct(yarn_len, fabric_len):
    """ASTM D3883: crimp C = 100 (Y - F) / F."""
    return 100 * (yarn_len - fabric_len) / fabric_len


def takeup_pct(yarn_len, fabric_len):
    """ASTM D3883: take-up T = 100 (Y - F) / Y."""
    return 100 * (yarn_len - fabric_len) / yarn_len


def warp_lb_per_m(ends, warp_crimp_pct, warp_ne):
    """LF-09: lb of warp per metre of cloth."""
    return ends * YD_PER_M * (1 + warp_crimp_pct / 100) / (HANK_YD * warp_ne)


def weft_lb_per_m(ppi, reed_width_in, weft_ne):
    """LF-10: lb of weft per metre of cloth (weft length per pick = reed width)."""
    picks_per_m = ppi * IN_PER_M
    return picks_per_m * (reed_width_in / 36) / (HANK_YD * weft_ne)


def warp_kg(ends, cloth_m, warp_crimp_pct, tex):
    return ends * cloth_m * (1 + warp_crimp_pct / 100) * tex / 1_000_000


def weft_kg(ppi, cloth_m, reed_width_m, tex):
    return ppi * IN_PER_M * cloth_m * reed_width_m * tex / 1_000_000


def gsm_from_ne(epi, ppi, warp_ne, weft_ne, warp_crimp_pct, weft_crimp_pct):
    """LF-12 (textileschool form): 23.25 x [EPI(1+c1)/Ne1 + PPI(1+c2)/Ne2]."""
    k = TEX_PER_NE / 25.4          # 23.25
    return k * (epi * (1 + warp_crimp_pct / 100) / warp_ne +
                ppi * (1 + weft_crimp_pct / 100) / weft_ne)


def gsm_from_lb_per_m(lb_per_m, cloth_width_in):
    return lb_per_m * G_PER_LB / (cloth_width_in * 0.0254)


def gsm_from_sample(weight_g, length_m, width_m):
    return weight_g / (length_m * width_m)


# ---------------------------------------------------------------- beams and sizing (LF-13..LF-18)
def yarn_in_beam_lb(ends, beam_len_m, warp_ne):
    return ends * beam_len_m * YD_PER_M / (HANK_YD * warp_ne)


def cloth_from_beam(beam_len_m, warp_crimp_pct):
    return beam_len_m / (1 + warp_crimp_pct / 100)


def beam_len_for_cloth(cloth_m, warp_crimp_pct, gaiting_and_end_m=0):
    return cloth_m * (1 + warp_crimp_pct / 100) + gaiting_and_end_m


def size_pickup_pct(sized_weight, unsized_weight):
    """LF-16 factory form: (sized - unsized) / unsized x 100 (same moisture basis!)."""
    return 100 * (sized_weight - unsized_weight) / unsized_weight


def sizing_waste(sent, in_beams, returned):
    w = sent - in_beams - returned
    return w, 100 * w / sent


def beam_meters_left(beam_len_m, cloth_woven_m, warp_crimp_pct):
    return beam_len_m - cloth_woven_m * (1 + warp_crimp_pct / 100)


# ---------------------------------------------------------------- production (LF-19..LF-26)
def max_m_per_hour(rpm, ppi, picks_per_rev=1):
    return rpm * picks_per_rev * 60 / (ppi * IN_PER_M)


def theoretical_m(rpm, ppi, hours, eff_pct=100):
    return max_m_per_hour(rpm, ppi) * hours * eff_pct / 100


def meters_from_picks(picks, ppi):
    return picks / (ppi * IN_PER_M)


def efficiency_pct(actual_picks_or_m, possible_picks_or_m):
    return 100 * actual_picks_or_m / possible_picks_or_m


def weft_insertion_rate(rpm, reed_width_m):
    """m of weft per minute (ITU lecture): speed x working width (x efficiency if wanted)."""
    return rpm * reed_width_m


def utilisation_pct(run_min, available_min):
    return 100 * run_min / available_min


def downtime_pct(stop_min, available_min):
    return 100 * stop_min / available_min


def oee(avail, perf, qual):
    return avail * perf * qual


# ---------------------------------------------------------------- consumption and waste (LF-27..LF-29)
def waste_pct(input_qty, good_output_qty):
    return 100 * (input_qty - good_output_qty) / input_qty


def weft_waste_pct(issued, cloth_m, std_weft_lb_per_m, returned=0):
    used = issued - returned
    theo = cloth_m * std_weft_lb_per_m
    return used - theo, 100 * (used - theo) / used


# ---------------------------------------------------------------- inspection (LF-30)
def points_per_100_sq_yd(points, yards_inspected, width_in):
    return points * 3600 / (yards_inspected * width_in)


# ---------------------------------------------------------------- maintenance (LF-31..LF-33)
def mtbf(operating_h, failures): return operating_h / failures
def mttr(repair_h, failures): return repair_h / failures
def inherent_availability(mtbf_h, mttr_h): return mtbf_h / (mtbf_h + mttr_h)


# ---------------------------------------------------------------- money (LF-34..LF-40)
def wage_per_meter(meters, rate): return meters * rate


def wage_per_pick_convention(meters, ppi, rate_per_pick):
    """South-Asian 'per pick' convention: cloth length x PPI x rate. The length unit
    (metre or yard) is a factory convention and MUST be stored with the rate."""
    return meters * ppi * rate_per_pick


def wage_per_1000_actual_picks(picks, rate_per_1000):
    return picks / 1000 * rate_per_1000


def conversion_charge(meters, ppi, rate_per_pick):
    return meters * ppi * rate_per_pick


def weighted_average(rows):
    q = sum(r[0] for r in rows)
    v = sum(r[0] * r[1] for r in rows)
    return q, v, v / q


def fifo_issue(layers, qty):
    """layers: list of [qty, rate] oldest first. Returns cost of qty issued."""
    cost, left = 0.0, qty
    for layer in layers:
        take = min(layer[0], left)
        cost += take * layer[1]
        left -= take
        if left <= 1e-12:
            break
    if left > 1e-9:
        raise ValueError("FIFO issue exceeds stock - negative stock blocked")
    return cost


# ================================================================ worked examples
_checks = 0


def check(label, got, want, tol=0.01):
    global _checks
    ok = math.isclose(got, want, rel_tol=0, abs_tol=tol)
    print(f"{'OK ' if ok else 'BAD'} {label}: {got:,.4f} (expected {want:,.4f})")
    assert ok, label
    _checks += 1


def main():
    # ---- reference cloth Q-REF: 30s x 30s / 76 x 68 / 63 in, warp crimp 8 %, weft crimp 5 %
    EPI, PPI, W, NE_W, NE_F, CW, CF = 76, 68, 63, 30, 30, 8, 5

    print("\n== Count conversions")
    check("Ne 30 -> tex", ne_to_tex(30), 19.683, 0.001)
    check("Ne 30 -> Nm", ne_to_nm(30), 50.80, 0.01)
    check("Ne 30 -> denier", ne_to_denier(30), 177.17, 0.01)
    check("150 denier -> Ne", denier_to_ne(150), 35.43, 0.01)
    check("Ne 40 -> tex (textileschool example 14.76)", ne_to_tex(40), 14.76, 0.01)
    check("1 lb of Ne 30 = 25,200 yd -> 1 lb", yarn_weight_lb_from_length_yd(25200, 30), 1.0, 1e-9)

    print("\n== Bags")
    check("net of 10 bags, gross 460.5 kg, tare 0.35 kg/bag", net_weight(460.5, 0.35, 10), 457.0)
    check("invoice vs net difference (457.0 - 453.6)", 457.0 - 10 * 45.36, 3.4)
    check("conditioned weight 1000 kg oven-dry @ 8.5 %", conditioned_weight(1000, 8.5), 1085.0)

    print("\n== Construction")
    ends = total_ends(EPI, W)
    check("ends body 76 x 63", ends, 4788, 0)
    check("ends with 2 x 24 selvedge", total_ends(EPI, W, 48), 4836, 0)
    rw = reed_width(W, CF)
    check("reed width 63 x 1.05", rw, 66.15)
    check("reed count (2 ends/dent) dents per inch", reed_count_dpi(ends, rw, 2), 36.19)
    check("crimp 106 vs 100", crimp_pct(106, 100), 6.0)
    check("take-up 106 vs 100", takeup_pct(106, 100), 5.66)
    wl = warp_lb_per_m(ends, CW, NE_W)
    fl = weft_lb_per_m(PPI, rw, NE_F)
    check("warp lb/m", wl, 0.22441, 0.0001)
    check("weft lb/m", fl, 0.19521, 0.0001)
    check("yarn lb per 1,000 m incl. 3 % waste", (wl + fl) * 1000 * 1.03, 432.20, 0.05)
    tex = ne_to_tex(30)
    check("warp kg per 1,000 m (tex form)", warp_kg(ends, 1000, CW, tex), 101.78, 0.01)
    check("warp kg equals lb form x 0.4536", wl * 1000 * G_PER_LB / 1000, 101.79, 0.05)
    check("weft kg per 1,000 m (tex form)", weft_kg(PPI, 1000, rw * 0.0254, tex), 88.54, 0.01)
    check("GSM via lb/m", gsm_from_lb_per_m(wl + fl, W), 118.94, 0.05)
    check("GSM via 23.25 formula", gsm_from_ne(EPI, PPI, NE_W, NE_F, CW, CF), 118.94, 0.01)
    check("textileschool GSM example 120x80 40s 6%/4%", gsm_from_ne(120, 80, 40, 40, 6, 4), 122.3, 0.2)
    check("GSM from 10x10 cm swatch weighing 1.19 g", gsm_from_sample(1.19, 0.1, 0.1), 119.0)

    print("\n== Beam and sizing")
    yib = yarn_in_beam_lb(ends, 1080, NE_W)
    check("yarn in beam 1,080 m", yib, 224.41, 0.01)
    check("cloth from beam", cloth_from_beam(1080, CW), 1000.0)
    check("beam length for 1,000 m + 6 m gaiting/end", beam_len_for_cloth(1000, CW, 6), 1086.0)
    check("size pick-up 238 on 224.41", size_pickup_pct(238, yib), 6.06, 0.01)
    w, wp = sizing_waste(500, 2 * yib, 38)
    check("sizing waste lb (500 - 448.82 - 38)", w, 13.18, 0.01)
    check("sizing waste %", wp, 2.64, 0.01)
    check("beam metres left after 300 m cloth", beam_meters_left(1080, 300, CW), 756.0)
    check("tana lb left on beam", 756 * yib / 1080, 157.08, 0.01)

    print("\n== Production")
    check("max m/h shuttle 140 rpm PPI 68", max_m_per_hour(140, PPI), 3.1377, 0.0005)
    check("12 h shift @ 80 %", theoretical_m(140, PPI, 12, 80), 30.12, 0.01)
    check("air-jet 700 rpm 24 h @ 85 %", theoretical_m(700, PPI, 24, 85), 320.04, 0.01)
    check("metres from 80,315 picks", meters_from_picks(80315, PPI), 30.0, 0.01)
    check("efficiency by picks over 180 running-hours window, 1,206,000 / 1,512,000", efficiency_pct(1_206_000, 140 * 60 * 180), 79.76, 0.01)
    check("efficiency by picks one shift 80,315 / (140 x 720)", efficiency_pct(80315, 140 * 720), 79.68, 0.01)
    check("running efficiency 30 m in 612 run-min", efficiency_pct(30, 140 * 612 / (PPI * IN_PER_M)), 93.74, 0.01)
    check("efficiency by metres 30 / 37.65", efficiency_pct(30, max_m_per_hour(140, PPI) * 12), 79.68, 0.01)
    check("textilelearner shift ex. 30 looms 200 ppm PPI 51 12 h 90 %",
          30 * theoretical_m(200, 51, 12, 90), 1936.38, 0.1)
    check("WIR 700 rpm x 1.68 m", weft_insertion_rate(700, 1.68), 1176.0)
    check("utilisation 612 / 720 min", utilisation_pct(612, 720), 85.0)
    check("downtime 108 / 720 min", downtime_pct(108, 720), 15.0)
    check("OEE wiki example", oee(0.866, 0.93, 0.913), 0.7353, 0.0005)

    print("\n== Weft and waste")
    ww, wwp = weft_waste_pct(205, 1000, fl)
    check("weft waste lb (beam)", ww, 9.79, 0.01)
    check("weft waste % (beam)", wwp, 4.78, 0.01)
    check("weft waste % single shift 6.2 lb / 30 m", weft_waste_pct(6.2, 30, fl)[1], 5.54, 0.01)
    check("generic waste % 1,000 in 962 good", waste_pct(1000, 962), 3.8)

    check("client warp balance K.4", 500 - 2000 * wl * 1.03, 37.72, 0.01)
    check("client weft balance K.4", 420 - 2000 * fl * 1.03, 17.87, 0.01)
    check("breakdown loss 96 min", 96 * max_m_per_hour(140, PPI) / 60, 5.02, 0.01)
    print("\n== Inspection")
    check("4-point: 28 pts, 120 yd, 63 in", points_per_100_sq_yd(28, 120, 63), 13.33, 0.01)

    print("\n== Maintenance")
    m1, m2 = mtbf(1000, 3), mttr(10, 5)
    check("MTBF IBM example", m1, 333.33, 0.01)
    check("MTTR IBM example", m2, 2.0)
    check("inherent availability 333.3 / 335.3", inherent_availability(m1, m2), 0.9940, 0.0001)

    print("\n== Money")
    check("wage per metre 1,000 m x Rs 6", wage_per_meter(1000, 6), 6000)
    check("wage per-pick convention 1,000 m x 68 x Rs 0.08", wage_per_pick_convention(1000, 68, 0.08), 5440)
    picks_1000m = 1000 * PPI * IN_PER_M
    check("actual picks in 1,000 m", picks_1000m, 2_677_165.4, 1)
    check("wage per 1,000 actual picks @ Rs 2", wage_per_1000_actual_picks(picks_1000m, 2), 5354.33, 0.01)
    check("conversion 1,000 m x 68 x Rs 0.15", conversion_charge(1000, 68, 0.15), 10200)
    q, v, r = weighted_average([(500, 300), (1000, 310)])
    check("weighted average rate", r, 306.67, 0.01)
    check("FIFO cost of 700 lb", fifo_issue([[500, 300], [1000, 310]], 700), 212000)

    # cost sheet for one beam of Q-REF (1,000 m) - see references/05 and 07
    warp_cost = yib * 300                      # yarn in beam x Rs/lb
    sizing = 20000                             # sizing charge for this beam
    weft_cost = 205 * 280                      # bana issued x Rs/lb
    wages = 5440
    overhead = 1000 * 14                       # power + salaries + repairs absorbed @ Rs 14/m
    waste_credit = (w / 2 + ww) * 60            # yarn waste sold @ Rs 60/lb
    total = warp_cost + sizing + weft_cost + wages + overhead - waste_credit
    check("beam warp cost", warp_cost, 67322.83, 0.01)
    check("total cost of 1,000 m", total, 163180.00, 0.01)
    cpm = total / 1000
    check("cost per metre", cpm, 163.18, 0.01)
    check("cost per 100 m than", cpm * 100, 16318.00, 0.01)
    a_m, b_m = 950, 50
    a_price, b_price = 185, 140
    revenue = a_m * a_price + b_m * b_price
    check("revenue A+B", revenue, 182750)
    check("gross profit if all 1,000 m sold", revenue - total, 19570.00, 0.01)

    print(f"\nALL CHECKS PASSED ({_checks} checks)")


if __name__ == "__main__":
    main()
