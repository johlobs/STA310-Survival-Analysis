"""Narrated figure videos for STA310 (local build).

Each video is a list of steps. A step is one figure (matplotlib) plus one
narration line (Kokoro, Maya's voice). The figure appears first, the voice
starts after a short lead-in, and the figure stays while the line is spoken.
Steps can end a concept (a longer breath) or be a viewer task (pause prompt
plus a silent gap). ffmpeg (from imageio-ffmpeg) joins everything into one mp4.

Every slide carries a reference to Collett (2023), 4th ed., printed pages.

Usage:  python video/build_video.py functions
Output: video/<name>.mp4
"""
import subprocess
import sys
import textwrap
import wave
from pathlib import Path

import imageio_ffmpeg
import matplotlib

matplotlib.use("Agg")
import matplotlib.patches
import matplotlib.pyplot as plt
import numpy as np
from kokoro_onnx import Kokoro

HERE = Path(__file__).resolve().parent
KOKORO_DIR = Path("C:/Users/nepet/tools/kokoro")
VOICE, LANG, SPEED = "af_nicole", "en-us", 1.0
W, H, DPI = 12.8, 7.2, 100  # 1280 x 720
NAVY, BLUE, GREEN, ORANGE, GREY, RED = "#1f3a5f", "#2f6db5", "#2f9e44", "#d9822b", "#6c757d", "#b02a37"

LEAD_IN = 1.3      # seconds the slide is shown before the voice starts
TAIL = 0.6         # after a normal step
BREATH = 2.5       # after the last step of a concept
TASK_GAP = 4.0     # short silence after a viewer task: the viewer pauses the video themselves (user: 0.5 s shorter, 2026-11-12)

plt.rcParams.update({
    "font.size": 17, "axes.titlesize": 21, "axes.labelsize": 17,
    "axes.spines.top": False, "axes.spines.right": False,
    "mathtext.fontset": "dejavusans",
})


# ---------------------------------------------------------------- figure helpers
def canvas(title, subtitle=None, ref=None):
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    fig.patch.set_facecolor("white")
    fig.text(0.04, 0.92, title, fontsize=27, va="center", weight="bold", color=NAVY)
    if subtitle:
        fig.text(0.04, 0.845, subtitle, fontsize=16, color=GREY)
    if ref:
        fig.text(0.96, 0.845, "Collett (2023) " + ref, fontsize=13, color=GREY, ha="right")
    return fig


def legend_box(fig, lines, x=0.675, y=0.77, width=0.30, wrap=30):
    """Definitions panel: every symbol on screen is defined here. Text is wrapped to fit the box."""
    rows = [(sym, textwrap.fill(txt, wrap)) for sym, txt in lines]
    line_h = 0.036
    heights = [line_h * (txt.count("\n") + 1) + 0.03 for _, txt in rows]
    total = 0.06 + sum(heights)
    fig.patches.append(matplotlib.patches.FancyBboxPatch(
        (x - 0.015, y - total), width + 0.01, total + 0.02, boxstyle="round,pad=0.005",
        transform=fig.transFigure, fc="#f4f6f8", ec="#d5dbe1", zorder=-1))
    fig.text(x, y, "On this slide", fontsize=15, weight="bold", color=NAVY, va="top")
    yy = y - 0.055
    for (sym, txt), hgt in zip(rows, heights):
        fig.text(x, yy, sym, fontsize=18, color="black", va="top")
        fig.text(x + 0.07, yy, txt, fontsize=12.5, color="#333", va="top", linespacing=1.3)
        yy -= hgt


BAND_Y = 0.15  # nothing important below this line: the player's controls cover it when paused
PURPLE = "#6f42c1"


def task_box(fig, text, y=None, n=None):
    """A viewer task: in a band above the bottom 15 % of the frame. n = task number, shown in the header."""
    y = BAND_Y
    text = "\n".join(textwrap.fill(t, 88) for t in text.split("\n"))
    head = "PAUSE THE VIDEO" + (f" · TASK {n}" if n else "")
    fig.text(0.5, y, head + "\n" + text, fontsize=16, ha="center", va="bottom", color=RED, weight="bold", linespacing=1.5,
             bbox=dict(boxstyle="round,pad=0.6", fc="#fdecee", ec=RED))


def answer(fig, text):
    fig.text(0.5, BAND_Y + 0.02, text, fontsize=17, ha="center", va="bottom", color=RED, weight="bold", linespacing=1.4)


def etym(fig, text, y=0.805):
    fig.text(0.04, y, "Word origin: " + text, fontsize=13, color=PURPLE, style="italic")


def tts(text):
    """Narration tweaks that only affect the voice: 'event free' is one concept."""
    return text.replace("event free", "event-free").replace("Event free", "Event-free")


# Example used throughout: Weibull hazard h(t) = lambda*gamma*t^(gamma-1), Collett eq. (5.4). Time in years.
LAM, GAM = 0.0275, 1.6
t = np.linspace(0, 10, 400)
h = LAM * GAM * t ** (GAM - 1)
Hc = LAM * t ** GAM
S = np.exp(-Hc)


def Sf(x):
    return np.exp(-LAM * np.asarray(x, float) ** GAM)


def ax_main(fig, rect=(0.09, 0.33, 0.54, 0.45)):
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 10)
    ax.set_xlabel("time t (years)")
    ax.grid(alpha=0.25)
    return ax


DEF_T = (r"$T$", "survival time: time from the time origin (e.g. diagnosis) to the event. A random variable.")
DEF_t = (r"$t$", "a time point we choose to look at")


# ---------------------------------------------------------------- video: functions
def functions_steps():
    steps = []

    def add(draw, text, end=None):
        steps.append((draw, text, end))

    # --- 0. Title
    def s_title():
        fig = canvas("Three views of one story", "Survivor function, hazard and cumulative hazard", "§1.4, pp. 11–13")
        fig.text(0.08, 0.66, r"$S(t)$   who is still event free?", fontsize=25, color=BLUE)
        fig.text(0.08, 0.55, r"$h(t)$   how fast are events happening right now?", fontsize=25, color=ORANGE)
        fig.text(0.08, 0.44, r"$H(t)$   how much risk has piled up so far?", fontsize=25, color=GREEN)
        fig.text(0.08, 0.26, "Have paper and a pen ready. There are four short tasks.", fontsize=18, color=GREY)
        return fig
    add(s_title, "Three functions describe the same survival data, and each answers a different question. "
                 "Get a pen and paper. There are four short tasks along the way.", "breath")

    # --- 1. Basic concepts: event, time origin, T and t
    def s_basics(show_t=False):
        fig = canvas("First: what is being measured?", "Time from a starting point to an event", "§1.1–1.2, pp. 1–5; §1.4.1, p. 11")
        ax = fig.add_axes((0.13, 0.18, 0.50, 0.58))
        times = [2.1, 6.5, 4.0, 8.7, 3.2]
        for i, tt in enumerate(times):
            ax.plot([0, tt], [i, i], color=NAVY, lw=3)
            ax.plot(tt, i, "o", color=RED, ms=12)
            ax.text(tt, i + 0.3, f"T = {tt:g}", ha="center", va="bottom", fontsize=15)
        ax.set_yticks(range(5), [f"person {i + 1}" for i in range(5)])
        ax.set_xlim(0, 10)
        ax.set_ylim(-0.6, 5.0)
        ax.set_xlabel("years since time origin")
        ax.spines["left"].set_visible(False)
        if show_t:
            ax.axvline(5, color=GREY, ls="--", lw=2)
            ax.text(5.1, 4.75, "t = 5", color=GREY, fontsize=16, va="center")
        legend_box(fig, [("0", "the time origin: the same starting event for everyone, e.g. diagnosis or surgery"),
                         ("●", "the event, e.g. death or relapse"), DEF_T] + ([DEF_t] if show_t else []))
        return fig
    add(lambda: s_basics(False), "First, what are we measuring? Every person has a starting point, the time origin. "
                                 "For example, the day of diagnosis. Then we wait for an event, such as death or relapse. "
                                 "The time between the two is the survival time, capital T. Different people get different values, "
                                 "so T is a random variable with a distribution.")
    add(lambda: s_basics(True), "Small t is just a time point that we choose to look at, for example five years. "
                                "The three functions all ask a question about the people at time t.", "breath")

    # --- 2. Survivor function
    def s_S(mark=0):
        fig = canvas(r"Survivor function  $S(t) = P(T \geq t)$", "The probability of still being event free at time t",
                     "§1.4.1, eq. (1.2), p. 11")
        ax = ax_main(fig)
        ax.plot(t, S, color=BLUE, lw=3.5)
        ax.set_ylim(0, 1.05)
        ax.set_ylabel(r"$S(t)$")
        if mark >= 1:
            s5 = Sf(5)
            ax.plot([5, 5, 0], [0, s5, s5], ls="--", color=GREY)
            ax.plot(5, s5, "o", color=BLUE, ms=11)
            ax.annotate(f"S(5) ≈ {s5:.2f}", (5, s5), (6.3, 0.85), fontsize=17,
                        arrowprops=dict(arrowstyle="->", color=GREY))
        if mark == 2:
            task_box(fig, "Read off S(8), the value at t = 8 years. What does it mean, in one sentence?")
        if mark == 3:
            s8 = Sf(8)
            ax.plot([8, 8, 0], [0, s8, s8], ls="--", color=RED)
            ax.plot(8, s8, "o", color=RED, ms=11)
            ax.annotate(f"S(8) ≈ {s8:.2f}: just under half\nare still event free\nat 8 years", (8, s8), (0.3, 0.06),
                        fontsize=15, color=RED, arrowprops=dict(arrowstyle="->", color=RED))
        legend_box(fig, [DEF_T, DEF_t, (r"$S(t)$", "share still event free at t. Starts at 1, never goes up.")])
        if mark == 0:
            etym(fig, "survive, Latin super 'beyond' + vivere 'to live': to live beyond time t.")
        return fig
    add(lambda: s_S(0), "The survivor function, S of t, is the probability that the survival time is at least t. "
                        "In other words, that the event has not happened yet at time t. "
                        "It starts at one, because at time zero nobody has had the event, and it can only go down or stay flat. "
                        "The word survive is Latin, super and vivere: to live beyond. S of t is the chance of living beyond time t.")
    add(lambda: s_S(1), "Read it like this. At five years the curve is at about zero point seven. "
                        "So about seventy percent are still event free five years after the time origin.")
    add(lambda: s_S(2), "Your turn. Pause the video. Read off S of eight, the value of the curve at eight years, and write one sentence about what it means.", "task")
    add(lambda: s_S(3), "S of eight is about zero point four six. Just under half of the group is still event free eight years after the start.",
        "breath")

    # --- 3. Hazard: build the idea from a year-by-year table
    years = np.arange(1, 11)
    at_risk = 1000 * Sf(years - 1)
    events = 1000 * (Sf(years - 1) - Sf(years))
    share = events / at_risk

    def s_table(rows=3):
        fig = canvas("What is a hazard? Start with 1000 people", "Count year by year, among those still event free",
                     "§1.4.2, p. 11")
        cols = ["year", "at risk at start", "events during year", "events ÷ at risk"]
        xs = [0.08, 0.22, 0.45, 0.68]
        for x, c in zip(xs, cols):
            fig.text(x, 0.72, c, fontsize=17, weight="bold", color=NAVY)
        for r in range(rows):
            y = 0.63 - r * 0.075
            vals = [f"{years[r]}", f"{at_risk[r]:.0f}", f"{events[r]:.0f}", f"{events[r]:.0f} ÷ {at_risk[r]:.0f} = {share[r]:.3f}"]
            for x, v in zip(xs, vals):
                fig.text(x, y, v, fontsize=17, color=ORANGE if x == xs[3] else "black")
        if rows == 1:
            etym(fig, "hazard, Old French hasard, a dice game; probably via Spanish azar from Arabic az-zahr, 'the die'.", y=0.80)
        fig.text(0.08, 0.2, "The last column is the share of those still at risk who have the event.\n"
                             "That conditional share, per unit of time, is the idea behind the hazard.", fontsize=17, color="#333")
        return fig
    add(lambda: s_table(1), "Before any formula, what is a hazard? Imagine a thousand people at the time origin. "
                            "In the first year, twenty seven of them have the event. Twenty seven out of a thousand. "
                            "The word hazard comes from an old French dice game, hasard, probably from the Arabic az-zahr, the die. "
                            "Keep that picture: each year, everyone still in the game rolls the dice. Those who have had the event no longer roll.")
    add(lambda: s_table(3), "In year two, only nine hundred and seventy three are still at risk, and fifty three of them have the event. "
                            "In year three, sixty seven out of nine hundred and twenty. "
                            "The last column divides the events by the number still at risk. "
                            "That conditional share, per unit of time, is the idea behind the hazard. "
                            "We only ever divide by the people who could still have the event.")

    def s_bars(task=0):
        fig = canvas("Fewer events, yet a higher hazard", "Same 1000 people, two different questions", "§1.4.2, p. 11")
        ax1 = fig.add_axes((0.07, 0.36, 0.38, 0.40))
        ax1.bar(years, events, color=GREY)
        ax1.set_title("events per year (out of the 1000)", fontsize=16)
        ax1.set_xlabel("year")
        ax1.set_xticks(years)
        ax2 = fig.add_axes((0.56, 0.36, 0.38, 0.40))
        ax2.bar(years, share, color=ORANGE)
        ax2.set_title("events ÷ still at risk  (≈ hazard)", fontsize=16)
        ax2.set_xlabel("year")
        ax2.set_xticks(years)
        if task == 1:
            task_box(fig, "Year 2: 53 of 973 at risk.  Year 9: 68 of 465.  Which has the higher hazard?")
        if task == 2:
            fig.text(0.5, BAND_Y + 0.02, "Year 2: 53 ÷ 973 ≈ 0.054      Year 9: 68 ÷ 465 ≈ 0.146   →   year 9, almost three times higher",
                     fontsize=17, ha="center", color=RED, weight="bold")
        return fig
    add(lambda: s_bars(0), "Now compare two pictures of the same thousand people. On the left, the number of events each year. "
                           "It rises and then falls, because late on there are fewer people left to have the event. "
                           "On the right, the events divided by those still at risk. That keeps rising. "
                           "For each person who is still event free, the risk keeps growing, even when the total count of events falls.")
    add(lambda: s_bars(1), "Your turn. Pause the video. In year two, fifty three events among nine hundred and seventy three at risk. "
                           "In year nine, sixty eight among four hundred and sixty five. Which year has the higher hazard? Work out both shares.", "task")
    add(lambda: s_bars(2), "Year two, about zero point zero five. Year nine, about zero point one five. "
                           "Year nine has almost three times the hazard, even though the number of events is about the same.", "breath")

    def s_h(stage=0):
        fig = canvas(r"Hazard  $h(t) = \lim_{\delta t \to 0}\ \frac{P(t \leq T < t+\delta t \mid T \geq t)}{\delta t}$",
                     "From yearly shares to an instantaneous rate: the hazard curve" if stage == 0 else
                     "A rate, not a probability; the limit is a derivative",
                     "§1.4.2, eqs. 1.3–1.4, pp. 11–12")
        ax = ax_main(fig, rect=(0.09, 0.33, 0.54, 0.42))
        if stage == 0:
            ax.bar(years - 0.5, share, width=1.0, align="edge", color=ORANGE, alpha=0.35, label="yearly share: events ÷ still at risk")
        ax.plot(t, h, color=ORANGE, lw=3.5, label="h(t), the hazard")
        if stage == 0:
            ax.legend(loc="upper left", fontsize=14, frameon=False)
        ax.set_ylim(0, 0.2)
        ax.set_ylabel(r"$h(t)$  (per year)")
        if stage == 1:
            ax.axvspan(5, 5.4, color=ORANGE, alpha=0.2)
            ax.annotate("in a short interval δt after t:\nP(event) ≈ h(t) × δt", (5.2, LAM * GAM * 5.2 ** (GAM - 1)),
                        (0.4, 0.165), fontsize=15, arrowprops=dict(arrowstyle="->", color=GREY))
            fig.text(0.09, 0.2, r"Same limit as a derivative:  $h(t) = F'(t)\,/\,S(t) = f(t)\,/\,S(t)$   (eq. 1.4)", fontsize=15, color=NAVY)
            etym(fig, "rate, from pro rata parte 'by a fixed share'; instantaneous, Latin instans 'present, at hand'.", y=0.80)
        legend_box(fig, [DEF_T, DEF_t, (r"$\delta t$", "a short time interval after t"),
                         (r"$h(t)$", "event rate at t among those still at risk. Units: per year. Can be above 1.")])
        return fig
    add(lambda: s_h(0), "Make the intervals shorter: months, days, and in the end an instant. "
                        "The yearly shares become a smooth curve. That curve is the hazard, h of t. "
                        "The formula says exactly what we did in the table: the probability of the event in a short interval after t, "
                        "given that the person was still event free at t, divided by the length of the interval.")
    add(lambda: s_h(1), "So the hazard is a rate, not a probability. In a short window after t, the chance of the event is roughly the hazard "
                        "times the length of the window. Collett puts it this way: if time is measured in days, "
                        "the hazard is roughly the probability that someone at risk at the start of a day has the event during that day. "
                        "Because it is a rate per unit of time, it can be larger than one. "
                        "And notice the limit: shrink the interval and divide by its length. That is exactly how a derivative is defined. "
                        "The hazard is the derivative of the distribution function F, divided by S of t: f of t over S of t, equation one point four. "
                        "Rate comes from pro rata, by a fixed share, and instantaneous from instans, present. "
                        "Collett lists its other names: the hazard rate, the instantaneous death rate, and the actuaries' old name, the force of mortality.", "breath")

    # --- 4. Cumulative hazard
    def s_H(upto, task=0):
        fig = canvas(r"Cumulative hazard  $H(t) = \int_0^t h(u)\,du$", "The area under the hazard curve from 0 to t; its slope is h(t)",
                     "§1.4.3, eq. (1.7), p. 12")
        ax = ax_main(fig, rect=(0.09, 0.33, 0.54, 0.42))
        if upto == 3:
            etym(fig, "cumulative, Latin cumulus 'a heap': the risk piled up so far.", y=0.80)
        ax.plot(t, h, color=ORANGE, lw=3.5)
        m = t <= upto
        ax.fill_between(t[m], 0, h[m], color=GREEN, alpha=0.35)
        Hu = LAM * upto ** GAM
        if upto <= 3:
            ax.text(upto + 0.3, 0.02, f"← area = H({upto:g}) ≈ {Hu:.2f}", fontsize=17, color=GREEN, weight="bold", ha="left")
        else:
            ax.text(upto * 0.55, 0.02, f"area = H({upto:g}) ≈ {Hu:.2f}", fontsize=17, color=GREEN, weight="bold", ha="center")
        ax.set_ylim(0, 0.2)
        ax.set_ylabel(r"$h(t)$  (per year)")
        legend_box(fig, [DEF_t, (r"$u$", "a running time from 0 up to t, used inside the integral"),
                         (r"$H(t)$", "all the hazard added up from 0 to t. Never goes down. Can exceed 1.")])
        return fig
    add(lambda: s_H(3), "The cumulative hazard, capital H of t, adds up the hazard from zero to t. In a picture, it is the shaded area under the hazard curve. "
                        "Cumulative comes from the Latin cumulus, a heap. It is the heap of risk piled up so far.")
    add(lambda: s_H(5), "Move t to five years and the area grows. It can never shrink, because you only ever add more risk.")
    add(lambda: s_H(9), "At nine years the area is much bigger, because the hazard is high late on. "
                        "One way to read H of t, from Collett: the expected number of events by time t, "
                        "if the event could happen again and again. That is why it can be larger than one. "
                        "And the other way round: the slope of H at time t is the hazard at time t. H prime of t equals h of t. "
                        "Area one way, slope the other way.")

    def s_sketch(show=False):
        fig = canvas("Task: risk that falls after surgery", "High hazard just after surgery, then falling", "§1.4.3, p. 12")
        ax1 = fig.add_axes((0.07, 0.36, 0.38, 0.4))
        ax2 = fig.add_axes((0.56, 0.36, 0.38, 0.4))
        tt = np.linspace(0.05, 10, 300)
        hh = 0.5 * tt ** (-0.5) * 0.4
        ax1.set_title(r"$h(t)$", color=ORANGE)
        ax2.set_title(r"$H(t)$  = ?" if not show else r"$H(t)$", color=GREEN)
        ax1.plot(tt, hh, color=ORANGE, lw=3.5)
        if show:
            ax2.plot(tt, 0.4 * tt ** 0.5, color=GREEN, lw=3.5)
            answer(fig, "Steep at first (high hazard = steep slope), then flatter, but it never goes down.")
        else:
            task_box(fig, "The hazard is high just after surgery, then falls. Sketch H(t).")
        for ax in (ax1, ax2):
            ax.set_xlim(0, 10); ax.set_ylim(0, 1.5); ax.set_xlabel("t (years)"); ax.grid(alpha=0.25)
        return fig
    add(lambda: s_sketch(False), "Your turn. Pause the video. Here the hazard is high just after surgery and then falls. "
                                 "On your paper, sketch what the cumulative hazard looks like.", "task")
    add(lambda: s_sketch(True), "It rises steeply at first, while the hazard is high, and then more slowly. "
                                "But it never goes down. The slope of H is the hazard, so a falling hazard means slower growth, not a falling H.", "breath")

    # --- 5. The link
    def s_link(task=0):
        fig = canvas(r"The relationship  $S(t) = e^{-H(t)}$", r"Equivalently  $H(t) = -\log S(t)$   and   $h(t) = -\frac{d}{dt}\log S(t)$",
                     "§1.4.3, eqs. (1.5), (1.6), (1.8), p. 12")
        ax1 = fig.add_axes((0.07, 0.34, 0.38, 0.38))
        ax1.plot(t, Hc, color=GREEN, lw=3.5)
        ax1.set_title(r"$H(t)$", color=GREEN); ax1.set_xlabel("t (years)"); ax1.grid(alpha=0.25)
        ax2 = fig.add_axes((0.56, 0.34, 0.38, 0.38))
        ax2.plot(t, S, color=BLUE, lw=3.5)
        ax2.set_ylim(0, 1.05)
        ax2.set_title(r"$S(t) = e^{-H(t)}$", color=BLUE); ax2.set_xlabel("t (years)"); ax2.grid(alpha=0.25)
        H5 = LAM * 5 ** GAM
        ax1.plot(5, H5, "o", color=GREEN, ms=11)
        h5 = LAM * GAM * 5 ** (GAM - 1)
        tx = np.array([2.6, 7.4])
        ax1.plot(tx, H5 + h5 * (tx - 5), color=ORANGE, lw=3, ls="--")
        ax1.text(5.8, H5 + h5 * 0.8 - 0.06, "slope = h(5)", color=ORANGE, fontsize=14, va="top")
        ax2.plot(5, np.exp(-H5), "o", color=BLUE, ms=11)
        if task == 0:
            fig.text(0.5, 0.79, f"H(5) ≈ {H5:.2f}   →   S(5) = exp(−{H5:.2f}) ≈ {np.exp(-H5):.2f}", fontsize=19, ha="center")
        if task == 1:
            task_box(fig, "At t = 10 years, H(10) ≈ 1.1.  What is S(10)?")
        if task == 2:
            fig.text(0.5, 0.79, "S(10) = exp(−1.1) ≈ 0.33   (H > 1 exactly when S < 0.37)", fontsize=19, ha="center", color=RED)
        return fig
    add(lambda: s_link(0), "Here is the relationship that ties them together. S of t equals e to the minus H of t. "
                           "At five years the cumulative hazard is about zero point three six, and e to the minus zero point three six "
                           "is about zero point seven. The same seventy percent we read off the survival curve. As risk piles up, survival falls. "
                           "The dashed orange line is the slope of H at five years. That slope is the hazard at five years.")
    add(lambda: s_link(1), "Your turn. Pause the video. At ten years, the cumulative hazard is about one point one. What is S of ten?", "task")
    add(lambda: s_link(2), "e to the minus one point one is about zero point three three. A third are still event free. "
                           "Notice that H is above one exactly when S is below about zero point three seven, which is e to the minus one.", "breath")

    # --- 6. Constant hazard
    def s_const():
        fig = canvas("Special case: constant hazard (exponential)",
                     r"$h(t) = \lambda$   gives   $H(t) = \lambda t$   and   $S(t) = e^{-\lambda t}$", "§5.1.1, eq. (5.2), pp. 148–149")
        lam = 0.1
        for i, (y, lab, col) in enumerate([(np.full_like(t, lam), r"$h(t) = 0.1$", ORANGE),
                                           (lam * t, r"$H(t) = 0.1\,t$", GREEN),
                                           (np.exp(-lam * t), r"$S(t) = e^{-0.1t}$", BLUE)]):
            ax = fig.add_axes((0.06 + i * 0.32, 0.3, 0.26, 0.44))
            ax.plot(t, y, color=col, lw=3.5)
            ax.set_title(lab, color=col); ax.set_xlabel("t"); ax.set_ylim(0, 1.1); ax.grid(alpha=0.25)
        fig.text(0.06, 0.18, r"$\lambda$ (lambda): the constant rate, here 0.1 per year.   Median $= \log 2 / \lambda \approx 6.9$ years.",
                 fontsize=16, color=GREY)
        return fig
    add(s_const, "The simplest case. If the hazard is a constant, lambda, the cumulative hazard is a straight line, lambda times t, "
                 "and the survivor function is e to the minus lambda t. This is the exponential distribution. "
                 "With lambda zero point one per year, the median survival time is log two divided by lambda, about six point nine years. "
                 "The same share of those still at risk has the event every year, so the curve keeps flattening but never reaches zero.",
        "breath")

    # --- 7. Summary
    def s_sum():
        fig = canvas("Summary", "Three functions, one story", "§1.4, pp. 11–13; §5.1, p. 147")
        rows = [(r"$S(t)$", "probability still event free at t", "between 0 and 1, never rises", BLUE),
                (r"$h(t)$", "event rate now, among those still at risk", "0 to infinity, a rate per unit of time", ORANGE),
                (r"$H(t)$", "hazard added up from 0 to t", "0 to infinity, never falls", GREEN)]
        for i, (sym, what, rng, col) in enumerate(rows):
            y = 0.68 - i * 0.16
            fig.text(0.06, y, sym, fontsize=30, color=col)
            fig.text(0.20, y, what, fontsize=21)
            fig.text(0.20, y - 0.055, rng, fontsize=16, color=GREY)
        fig.text(0.06, 0.2, r"Relationship:  $S(t) = e^{-H(t)}$,   $H(t) = -\log S(t)$,   $h(t) = H'(t) = f(t)/S(t)$", fontsize=20, color=NAVY)
        return fig
    add(s_sum, "To sum up. S of t, who is still event free. h of t, how fast events happen right now, among those still at risk. "
               "Capital H of t, how much risk has piled up. Know one of them, and you know the other two. "
               "All of this is in Collett, section one point four, pages eleven to thirteen.")
    return steps


# ---------------------------------------------------------------- video: Cox model (lecture 3)
def cox_steps():
    """Lecture 3 in about three minutes: the Cox model, built around four numbered self tests (course goals first)."""
    steps = []

    def add(draw, text, end=None):
        steps.append((draw, text, end))

    def s_title():
        fig = canvas("The Cox model in three minutes", "Lecture 3 (12 Nov) · four tasks to test yourself", "Chapter 3, pp. 49–112")
        fig.text(0.06, 0.70, "Course goals this lecture serves (syllabus):", fontsize=19, weight="bold", color=NAVY)
        for i, g in enumerate(["Formulate, estimate and evaluate regression based survival models with several covariates",
                               "Explain the principles behind semi-parametric models, and interpret relative measures",
                               "Describe methods for non-proportional hazards"]):
            fig.text(0.08, 0.61 - i * 0.075, "•  " + g, fontsize=17, color="#333")
        fig.text(0.06, 0.30, "Have a pen and paper ready.", fontsize=18, color=GREY)
        return fig
    add(s_title, "Lecture three in three minutes. The course goals: formulate and evaluate a regression model for survival data, "
                 "interpret a relative measure, the hazard ratio, and know what to do when hazards are not proportional. "
                 "Get a pen. There are four tasks.", "breath")

    # --- 1. the model
    def s_model(task=0):
        fig = canvas(r"The model:  $h(t \mid x) = h_0(t)\cdot e^{b x}$", "Every group shares one curve; x multiplies it by a fixed factor",
                     "§3.1, pp. 49–51")
        ax = ax_main(fig, rect=(0.09, 0.36, 0.52, 0.40))
        ax.plot(t, h, color=BLUE, lw=3.5, label=r"$x = 0$:  $h_0(t)$")
        ax.plot(t, 2.5 * h, color=ORANGE, lw=3.5, label=r"$x = 1$:  $2.5 \times h_0(t)$")
        ax.set_ylim(0, 0.45)
        ax.set_ylabel(r"hazard $h(t)$")
        ax.legend(loc="upper left", fontsize=14, frameon=False)
        legend_box(fig, [(r"$h_0(t)$", "baseline hazard: the hazard when x = 0. Any shape."),
                         (r"$x$", "a covariate, e.g. tumour stained = 1, not stained = 0"),
                         (r"$b$", "regression coefficient = log hazard ratio"),
                         ("HR", "exp(b): the same at every t (the PH assumption)")], y=0.78)
        if task == 1:
            task_box(fig, "Smoking (x = 1 smoker, x = 0 non-smoker) has b = 0.693.  (a) What is the HR?\n"
                          "(b) Write one sentence that interprets it. Use the word hazard, not risk.", n=1)
        if task == 2:
            answer(fig, "HR = exp(0.693) = 2.0. Smokers have twice the hazard of non-smokers,\n"
                        "at every time point, with the other covariates held fixed.")
        return fig
    add(lambda: s_model(0), "The Cox model. The baseline hazard, h zero of t, is the hazard for x equal to zero. It can have any shape. "
                            "A covariate multiplies the whole curve by the same factor, e to the b. That factor is the hazard ratio. "
                            "Because the factor is the same at every time, the model is called proportional hazards.")
    add(lambda: s_model(1), "Task one. Pause the video.", "task")
    add(lambda: s_model(2), "e to the zero point six nine three is two. Smokers have twice the hazard, the risk right now among those "
                            "still event free, at every time point. That is not the same as twice the risk of dying within five years.", "breath")

    # --- 2. the PH assumption
    lt = np.linspace(np.log(0.3), np.log(10), 200)

    def s_ph(task=0):
        fig = canvas("Check the assumption: are the curves parallel?", r"Plot $\log(-\log \hat S(t))$ against $\log t$, one curve per group",
                     "§4.4, pp. 139–143 · Lecture 3, slides 2–6")
        for k, (lab, y2) in enumerate([("A", np.log(LAM) + GAM * lt + 0.9),
                                       ("B", np.log(0.12) + 0.6 * lt)]):
            ax = fig.add_axes((0.08 + k * 0.48, 0.38, 0.38, 0.36))
            ax.plot(lt, np.log(LAM) + GAM * lt, color=BLUE, lw=3.5)
            ax.plot(lt, y2, color=ORANGE, lw=3.5)
            ax.set_title(f"Variable {lab}", fontsize=18)
            ax.set_xlabel(r"$\log t$")
            ax.set_ylabel(r"$\log(-\log \hat S)$")
            ax.grid(alpha=0.25)
        if task == 1:
            task_box(fig, "(a) Which variable, A or B, breaks the proportional hazards assumption? Why?\n"
                          "(b) Name two ways to keep that variable in the analysis.", n=2)
        if task == 2:
            answer(fig, "(a) B: the curves cross, so the HR changes over time.  (b) Stratify by B (no HR for B),\n"
                        "or add a B × time interaction (one HR before a time point, another after).")
        return fig
    add(lambda: s_ph(0), "The model stands on one assumption: the hazard ratio does not change over time. To check it, "
                         "transform each group's Kaplan Meier curve to log minus log, and plot it against log time. "
                         "If hazards are proportional, the curves are parallel, a distance b apart. The formal test uses Schoenfeld "
                         "residuals: in R, cox dot z p h. If the assumption fails, you can stratify by the variable, or let its effect "
                         "change with time through an interaction.")
    add(lambda: s_ph(1), "Task two. Pause the video.", "task")
    add(lambda: s_ph(2), "Variable B. The curves cross, so the hazard ratio is not constant. Either stratify by B, which gives "
                         "every stratum its own baseline hazard but no hazard ratio for B, or add a time interaction.", "breath")

    # --- 3. partial likelihood
    def s_pl(task=0):
        fig = canvas("How b is estimated: the partial likelihood", "At each event time: who, of those still at risk, had the event?",
                     "§3.3.1–3.3.2, pp. 56–60")
        rows = [("Ann", "yes", "1", ORANGE), ("Bo", "yes", "1", "black"), ("Cia", "yes", "2", "black"), ("Dan", "no, event earlier", "–", GREY)]
        xs = [0.06, 0.17, 0.42]
        for x, c in zip(xs, ["person", "at risk now?", r"$e^{b x}$"]):
            fig.text(x, 0.74, c, fontsize=17, weight="bold", color=NAVY)
        for i, (nm, risk, e, col) in enumerate(rows):
            for x, v in zip(xs, [nm, risk, e]):
                fig.text(x, 0.675 - i * 0.06, v, fontsize=17, color=col)
        fig.text(0.06, 0.415, r"Ann has the event:   $\dfrac{e^{b x_{Ann}}}{\sum_{\mathrm{at\ risk}}\ e^{b x_j}} = \dfrac{1}{1+1+2} = 0.25$",
                 fontsize=20, color=ORANGE)
        legend_box(fig, [("R", "risk set: everyone still observed and event free just before the event time"),
                         ("P", "probability: fix b, ask how likely the data are"),
                         ("L", "likelihood: fix the data, ask which b makes them most likely"),
                         ("PL", "partial likelihood: h₀(t) is in every term, so it cancels")], y=0.78)
        if task == 1:
            task_box(fig, "Four people at risk have exp(b·x) = 1, 2, 2 and 3. The one with 3 has the event.\n"
                          "(a) This event's factor in the partial likelihood?  (b) Why is h₀(t) not needed?", n=3)
        if task == 2:
            answer(fig, "(a) 3 / (1 + 2 + 2 + 3) = 3/8 = 0.375.  (b) h₀(t) multiplies every term,\n"
                        "top and bottom, so it cancels. That is also why the Cox model has no intercept.")
        return fig
    add(lambda: s_pl(0), "How is b estimated? At each event time, look at the risk set: everyone still event free and under observation. "
                         "Ask: given that one event happened now, what is the probability that it was this person? "
                         "Their e to the b x, divided by the sum over the risk set. Multiply these factors over all event times. "
                         "That product is the partial likelihood. A likelihood turns a probability around: the data are fixed, and we look "
                         "for the b that makes them most likely. The baseline hazard cancels, so it is never needed.")
    add(lambda: s_pl(1), "Task three. Pause the video.", "task")
    add(lambda: s_pl(2), "Three divided by eight, zero point three seven five. And the baseline hazard multiplies every term, above and "
                         "below the line, so it cancels. That is why Cox is called semi-parametric.", "breath")

    # --- 4. reporting
    def s_report(task=0):
        fig = canvas("Report a result", "Breast cancer: stained versus unstained tumour, time to death", "§3.4.1, p. 61 · Lecture 3, slide 7")
        fig.text(0.08, 0.66, "HR = 2.48     95% CI 0.93 to 6.62", fontsize=30, color=NAVY)
        ax = fig.add_axes((0.08, 0.45, 0.84, 0.10))
        ax.set_xscale("log")
        ax.set_xlim(0.5, 10)
        ax.set_ylim(-1, 1)
        ax.plot([0.93, 6.62], [0, 0], color=NAVY, lw=4)
        ax.plot(2.48, 0, "o", color=NAVY, ms=14)
        ax.axvline(1, color=RED, ls="--", lw=2)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_xticks([0.5, 1, 2, 5, 10], ["0.5", "1", "2", "5", "10"])
        ax.minorticks_off()
        ax.set_xlabel("hazard ratio (log scale)")
        if task == 1:
            task_box(fig, "(a) Is there evidence of an effect at the 5% level?  (b) Write one sentence for a report.", n=4)
        if task == 2:
            answer(fig, "(a) No: the CI includes 1 (p ≈ 0.07).\n(b) Stained tumours had about 2.5 times the hazard of death,\n"
                        "but the estimate is imprecise (95% CI 0.93 to 6.62): a trend.")
        return fig
    add(lambda: s_report(0), "Last, report the result. The interval runs from zero point nine three to six point six two, "
                             "and the red line marks a hazard ratio of one: no difference.")
    add(lambda: s_report(1), "Task four. Pause the video.", "task")
    add(lambda: s_report(2), "The interval includes one, so there is no clear evidence at the five percent level. Report the hazard "
                             "ratio with its interval, and call it a trend.", "breath")

    def s_sum():
        fig = canvas("What you should be able to do", "Lecture 3 against the course goals", "§3.1, §3.3, §3.4, §4.4")
        rows = ["Write the Cox model and say what h₀(t), b and exp(b) mean",
                "Interpret an HR with its CI, using the word hazard",
                "Check proportional hazards: log(−log S) plot and Schoenfeld test",
                "Repair a violation: stratify, or add a time interaction",
                "Explain the partial likelihood: risk set, h₀(t) cancels"]
        for i, r in enumerate(rows):
            fig.text(0.06, 0.70 - i * 0.085, f"{i + 1}.  {r}", fontsize=19, color="#333")
        fig.text(0.06, 0.20, "Reread the slides for the tasks you missed.", fontsize=17, color=GREY)
        return fig
    add(s_sum, "To sum up: five things to be able to do after lecture three. "
               "For each task you missed, read the slides and the Collett pages on that slide again.")
    return steps


# ---------------------------------------------------------------- video: censoring and Kaplan-Meier (lecture 1)
KM_PAT = [(1, 4, 1), (2, 7, 0), (3, 10, 0), (4, 2, 1), (5, 5, 1), (6, 8, 1)]  # (patient, years, status 1 = event, 0 = censored)
KM_S = [(0, 1.0), (2, 5 / 6), (4, 4 / 6), (5, 3 / 6), (8, 1.5 / 6)]          # Kaplan-Meier steps for KM_PAT


def km_steps():
    """Lecture 1 in about three minutes: censoring, the Kaplan-Meier estimate and the median, with four numbered tasks."""
    steps = []

    def add(draw, text, end=None):
        steps.append((draw, text, end))

    def s_title():
        fig = canvas("Censoring and Kaplan–Meier in three minutes", "Lecture 1 (6 Nov) · four tasks to test yourself", "§1.2, §2.1, §2.4")
        fig.text(0.06, 0.70, "Course goals this lecture serves (syllabus):", fontsize=19, weight="bold", color=NAVY)
        for i, g in enumerate(["Account for basic concepts: time to event, censoring, survival function",
                               "Visualise, estimate and interpret survival curves"]):
            fig.text(0.08, 0.61 - i * 0.075, "•  " + g, fontsize=17, color="#333")
        fig.text(0.06, 0.38, "Have a pen and paper ready.", fontsize=18, color=GREY)
        return fig
    add(s_title, "Lecture one in three minutes. Get a pen: four tasks.")

    def s_cens(task=0):
        fig = canvas("Censoring: we know only that T is larger", "Six patients, followed for up to 10 years", "§1.2.1, p. 3 · Lecture 1, slides 7–13")
        ax = fig.add_axes((0.15, 0.36, 0.47, 0.42))
        for pid, tt, st in KM_PAT:
            y = 7 - pid
            ax.plot([0, tt], [y, y], color=NAVY, lw=3)
            if st:
                ax.plot(tt, y, "o", color=RED, ms=13)
            else:
                ax.plot(tt, y, "o", mfc="white", mec=NAVY, mew=2.5, ms=13)
        ax.set_yticks([7 - p for p, _, _ in KM_PAT], [f"patient {p}" for p, _, _ in KM_PAT])
        ax.set_xlim(0, 10.6)
        ax.set_ylim(0.4, 6.6)
        ax.set_xlabel("years since surgery")
        ax.spines["left"].set_visible(False)
        legend_box(fig, [("●", "event (death)"), ("○", "censored: left the study or the study ended, still event free"),
                         ("T", "survival time")], y=0.78)
        if task == 1:
            task_box(fig, "(a) Which patients are censored, and what do we know about T for patient 2?\n"
                          "(b) Why can we not simply drop the censored patients?", n=1)
        if task == 2:
            answer(fig, "(a) Patients 2 and 3. For patient 2 we only know T > 7 years.\n"
                        "(b) They were event free for 7 and 10 years: dropping them makes survival look too poor.")
        return fig
    add(lambda: s_cens(0), "A filled dot is a death. An open dot is censoring: the patient left the study, or the study ended, "
                           "while still event free. We know only that the survival time is longer.")
    add(lambda: s_cens(1), "Task one. Pause the video.", "task")
    add(lambda: s_cens(2), "Patients two and three. Their event free years are information, so we keep them.", "breath")

    def s_km(task=0):
        fig = canvas("Kaplan–Meier: multiply, event by event",
                     r"$\hat S(t)$ = product of $(1 - d_k / n_k)$ over the event times up to t", "§2.1.2, pp. 18–21 · Lecture 1, slides 19–22")
        cols = ["time", "n at risk", "events d", "1 − d/n", "Ŝ(t)"]
        xs = [0.06, 0.15, 0.28, 0.41, 0.53]
        for x, c in zip(xs, cols):
            fig.text(x, 0.74, c, fontsize=17, weight="bold", color=NAVY)
        shown = [("2", "6", "1", "5/6", "0.83"), ("4", "5", "1", "4/5", "?"), ("5", "4", "1", "3/4", "?")]
        for i, r in enumerate(shown):
            for x, v in zip(xs, r):
                col = RED if (task == 2 and v == "?") else "black"
                fig.text(x, 0.67 - i * 0.06, v if not (task == 2 and v == "?") else ["0.67", "0.50"][i - 1], fontsize=17, color=col)
        legend_box(fig, [(r"$n_k$", "number still at risk just before time t(k), censored ones included until they leave"),
                         (r"$d_k$", "number of events at t(k)"),
                         (r"$\hat S(t)$", "estimated share still event free at t")], y=0.78)
        if task == 1:
            task_box(fig, "Use the six patients. Fill in the two missing values of Ŝ(t). What is Ŝ(6)?", n=2)
        if task == 2:
            answer(fig, "Ŝ(6) = 5/6 × 4/5 × 3/4 = 0.50. Patient 2 (censored at 7) counts in every risk set up to 7.")
        return fig
    add(lambda: s_km(0), "Kaplan Meier. At each event time, take the share of those at risk who get past it, and multiply. "
                         "A censored patient counts in the risk set until they leave.")
    add(lambda: s_km(1), "Task two. Pause the video.", "task")
    add(lambda: s_km(2), "Zero point five. Five sixths, times four fifths, times three quarters.", "breath")

    def s_curve(task=0):
        fig = canvas("Read the curve: the median survival time", "The Kaplan–Meier curve for the six patients",
                     "§2.4, pp. 30–31 · Lecture 1, slides 23–25")
        ax = fig.add_axes((0.09, 0.36, 0.54, 0.40))
        xs_ = [x for x, _ in KM_S] + [10]
        ys_ = [y for _, y in KM_S]
        for k in range(len(ys_)):
            ax.plot([xs_[k], xs_[k + 1]], [ys_[k], ys_[k]], color=BLUE, lw=3.5)
            if k:
                ax.plot([xs_[k], xs_[k]], [ys_[k - 1], ys_[k]], color=BLUE, lw=3.5)
        for x in (7, 10):
            y = [yy for xx, yy in KM_S if xx <= x][-1]
            ax.plot([x, x], [y - 0.04, y + 0.04], color=NAVY, lw=2.5)
        ax.axhline(0.5, color=GREY, ls="--", lw=1.5)
        ax.set_xlim(0, 10.3)
        ax.set_ylim(0, 1.05)
        ax.set_xlabel("years since surgery")
        ax.set_ylabel(r"$\hat S(t)$")
        ax.grid(alpha=0.25)
        legend_box(fig, [("|", "a censored patient (tick mark)"),
                         (r"$t_{50}$", "median: smallest event time where Ŝ(t) falls below 0.5 (slide 25)")], y=0.78)
        if task == 1:
            task_box(fig, "Read off the median survival time. Careful: at 5 years Ŝ(t) is exactly 0.5.", n=3)
        if task == 2:
            answer(fig, "Median = 8 years: Ŝ(t) is 0.5 from year 5, and first falls below 0.5 at the event at 8 years.")
        return fig
    add(lambda: s_curve(0), "This is the same estimate as a curve. It steps down at each death. The small ticks are censored patients. "
                            "The median survival time is where the curve first falls below one half.")
    add(lambda: s_curve(1), "Task three. Pause the video.", "task")
    add(lambda: s_curve(2), "Eight years. At five years the curve is exactly one half, not below it.", "breath")

    def s_assume(task=0):
        fig = canvas("The key assumption: non-informative censoring", "A censored patient must be like those still at risk",
                     "§1.2.2, p. 4 · Lecture 1, slide 11")
        fig.text(0.06, 0.68, "OK: the study ends, or a patient moves abroad.", fontsize=19, color=GREEN)
        fig.text(0.06, 0.60, "Not OK: patients leave because they feel worse.", fontsize=19, color=RED)
        if task == 1:
            task_box(fig, "In a study, the sickest patients often drop out. Is the censoring non-informative?\n"
                          "Will Ŝ(t) be too high or too low?", n=4)
        if task == 2:
            answer(fig, "Informative: those who leave were at higher risk.\n"
                        "The risk set keeps the healthier ones, so Ŝ(t) is too high (too optimistic).")
        return fig
    add(lambda: s_assume(0), "Kaplan Meier assumes that a censored patient is like everyone else still at risk at that time.")
    add(lambda: s_assume(1), "Task four. Pause the video.", "task")
    add(lambda: s_assume(2), "Informative censoring. The curve looks too good.", "breath")

    def s_sum():
        fig = canvas("What you should be able to do", "Lecture 1 against the course goals", "§1.2, §2.1.2, §2.4")
        rows = ["Say what censoring is, and what it tells you about T",
                "Compute a Kaplan–Meier estimate by hand",
                "Read the median survival time off the curve",
                "Explain non-informative censoring and what breaks it"]
        for i, r in enumerate(rows):
            fig.text(0.06, 0.70 - i * 0.085, f"{i + 1}.  {r}", fontsize=19, color="#333")
        return fig
    add(s_sum, "Four things to be able to do. Reread the slides for any task you missed.")
    return steps


# ---------------------------------------------------------------- reading videos: Collett tasks per lecture
COLLETT_PDF = Path("C:/Users/nepet/Documents/Studier/Masterprogram i tillämpad biostatistik/STA310 Survival Analysis/Literature/"
                   "Collett 2023 - Modelling survival data in medical research (4th ed).pdf")
PDF_OFFSET = 17  # printed page = PDF page - 17

# lecture: list of (section, printed pages, first printed page to show, what to look for, question, check)
READING_TASKS = {
    1: [("§1.2.1–1.2.2", "pp. 3–4", 3,
         ["right, left and interval censoring", "the independent censoring assumption"],
         "Give one example each of right, left and interval censoring. When is censoring not independent?",
         ["Right: still event free at the end of the study (T > c).",
          "Left: the event happened before the first visit (T < c).",
          "Interval: the event happened between two visits.",
          "Not independent: the reason for censoring is linked to survival,",
          "e.g. patients withdrawn because they get worse."]),
        ("§2.1.2", "pp. 18–21", 18,
         ["n_j at risk and d_j deaths at each death time", "the product formula", "a death and a censoring at the same time"],
         "A death and a censored time are recorded at the same time. Which is taken to come first, and what does that mean for n_j?",
         ["The censored time is taken to occur just after the death.",
          "So the censored person is still counted in n_j at that death time."]),
        ("§2.4", "pp. 30–31", 30,
         ["how the median is estimated from a step function", "percentiles", "when the median cannot be estimated"],
         "How does Collett define the estimated median? When can it not be estimated, and what do you report then?",
         ["The smallest observed survival time at which Ŝ(t) is below 0.5.",
          "If Ŝ(t) stays above 0.5 for all t, there is no estimate:",
          "report other percentiles, or Ŝ(t) at fixed times."])],
    2: [("§2.1.3", "p. 21", 21,
         ["the Nelson–Aalen estimate, eq. (2.5)", "how it compares with Kaplan–Meier"],
         "Which is larger, the Nelson–Aalen or the Kaplan–Meier estimate, and why? When is Nelson–Aalen better?",
         ["Nelson–Aalen is always at least as large,", "because exp(−x) ≥ 1 − x.",
          "It is better in small samples; with many at risk, the two are close."]),
        ("§2.6.2", "pp. 37–39", 37,
         ["Table 2.7: deaths and numbers at risk in two groups", "e₁ⱼ, the expected deaths", "U_L, V_L and W_L"],
         "What is e₁ⱼ? How are U_L and W_L formed, and which distribution does W_L follow if the groups do not differ?",
         ["e₁ⱼ = n₁ⱼ dⱼ / nⱼ: deaths expected in group I at t(j)",
          "if both groups share one hazard.",
          "U_L = sum of (d₁ⱼ − e₁ⱼ): observed minus expected.",
          "W_L = U_L² / V_L: chi-squared, 1 degree of freedom, under H₀."]),
        ("§5.1.2", "pp. 149–150", 149,
         ["the Weibull hazard h(t) = λγt^(γ−1)", "Figure 5.3: the hazard for different γ"],
         "What do the scale λ and the shape γ do? Sketch h(t) for γ < 1, γ = 1 and γ > 1.",
         ["γ < 1: the hazard falls.", "γ = 1: constant (the exponential distribution).", "γ > 1: the hazard rises.",
          "λ moves the whole hazard up or down."])],
    3: [("§3.1.1–3.1.2", "pp. 50–51", 50,
         ["ψ, the relative hazard", "why ψ is written as exp(β)", "the general proportional hazards model"],
         "What is ψ, and what does ψ < 1 mean for a new treatment? Why is ψ written as exp(β)?",
         ["ψ is the hazard ratio, new versus standard treatment, at any time.",
          "ψ < 1: lower hazard on the new treatment, so it is an improvement.",
          "ψ cannot be negative; exp(β) is positive for every β."]),
        ("§3.3.1", "pp. 56–58", 56,
         ["the risk set R(t(j))", "why the time between deaths is not used", "why it is called a partial likelihood"],
         "Why do the intervals between death times carry no information about β? Where do censored people enter?",
         ["h₀(t) can have any form, even zero between death times.",
          "Censored people are not in any numerator, but they are in the risk sets",
          "at the death times before they were censored."]),
        ("§4.4.1–4.4.2", "pp. 139–141", 139,
         ["the log-cumulative hazard plot", "scaled Schoenfeld residuals against time"],
         "Why should log-cumulative hazard curves be parallel under proportional hazards? What should a Schoenfeld plot show?",
         ["log H(t) = βx + log H₀(t): the groups differ by a constant,", "so the curves are parallel.",
          "Scaled Schoenfeld residuals against time: a flat line, no trend."])],
}


def page_image(fig, printed_page, rect=(0.04, 0.37, 0.26, 0.44)):
    """A small picture of the first Collett page of the section, to help find it in the book."""
    import fitz
    doc = fitz.open(str(COLLETT_PDF))
    pix = doc[printed_page + PDF_OFFSET - 1].get_pixmap(dpi=60)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
    ax = fig.add_axes(rect)
    ax.imshow(img)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#d5dbe1")


def reading_steps(lecture):
    tasks = READING_TASKS[lecture]
    steps = []

    def add(draw, text, end=None):
        steps.append((draw, text, end))

    def s_title():
        fig = canvas(f"Reading for lecture {lecture}: Collett", f"{len(tasks)} reading tasks · open the book next to the video",
                     "4th edition, 2023")
        for i, (sec, pages, _, _, _, _) in enumerate(tasks):
            fig.text(0.08, 0.68 - i * 0.08, f"{i + 1}.  {sec}, {pages}", fontsize=21, color="#333")
        fig.text(0.06, 0.32, "For each task: pause, read the pages, write your answer, then play to check.",
                 fontsize=18, color=GREY)
        return fig
    add(s_title, f"Reading for lecture {lecture}. Open Collett. For each task, pause the video, read the pages, "
                 "write your answer, and then play to check it.", "breath")

    for n, (sec, pages, first, look, q, check) in enumerate(tasks, 1):
        def s_task(show=False, sec=sec, pages=pages, first=first, look=look, q=q, check=check, n=n):
            fig = canvas(f"Task {n}:  Collett {sec}, {pages}", f"The left picture is printed page {first}, where the section starts",
                         f"{sec}, {pages}")
            page_image(fig, first)
            if show:
                fig.text(0.34, 0.76, "Check your answer", fontsize=19, weight="bold", color=RED, va="top")
                for i, line in enumerate(check):
                    fig.text(0.34, 0.69 - i * 0.055, line, fontsize=15, color="#333", va="top")
            else:
                fig.text(0.34, 0.76, "Look for", fontsize=19, weight="bold", color=NAVY, va="top")
                for i, item in enumerate(look):
                    fig.text(0.34, 0.69 - i * 0.055, "•  " + item, fontsize=16, color="#333", va="top")
                task_box(fig, q, n=n)
            return fig
        add(lambda f=s_task: f(False), f"Task {n}. Pause the video and read.", "task")
        add(lambda f=s_task: f(True), "Compare with your answer. Mark anything you missed.", "breath")
    return steps


def read1_steps():
    return reading_steps(1)


def read2_steps():
    return reading_steps(2)


def read3_steps():
    return reading_steps(3)


VIDEOS = {"functions": functions_steps, "cox": cox_steps, "km": km_steps,
          "read1": read1_steps, "read2": read2_steps, "read3": read3_steps}
OUT_DIR = Path("C:/Users/nepet/Documents/Studier/Videolektioner")  # all study videos live here
OUT_NAMES = {"functions": "STA310 Video 1 - Survivor, hazard and cumulative hazard.mp4",
             "cox": "STA310 Video 2 - The Cox model in three minutes.mp4",
             "km": "STA310 Video 3 - Censoring and Kaplan-Meier in three minutes.mp4",
             "read1": "STA310 Reading 1 - Collett for lecture 1.mp4",
             "read2": "STA310 Reading 2 - Collett for lecture 2.mp4",
             "read3": "STA310 Reading 3 - Collett for lecture 3.mp4"}


# ---------------------------------------------------------------- build
def silence(sr, sec):
    return np.zeros(int(sr * sec), np.float32)


def main(name, preview=False):
    steps = VIDEOS[name]()
    if not preview:
        sys.path.insert(0, "C:/Users/nepet/Documents/Studier/Lektionsverktyg")
        from overlap_check import guard
        guard(steps)
    work = HERE / f"_work_{name}"
    work.mkdir(exist_ok=True)
    if preview:
        for i, (draw, _, _) in enumerate(steps):
            fig = draw(); fig.savefig(work / f"s{i:02d}.png", dpi=60); plt.close(fig)
        print(f"{len(steps)} preview frames in {work}")
        return
    kokoro = Kokoro(str(KOKORO_DIR / "kokoro-v1.0.int8.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    clips = []
    for i, (draw, text, end) in enumerate(steps):
        png, wav, mp4 = work / f"s{i:02d}.png", work / f"s{i:02d}.wav", work / f"s{i:02d}.mp4"
        fig = draw()
        fig.savefig(png, dpi=DPI)
        plt.close(fig)
        audio, sr = kokoro.create(tts(text), voice=VOICE, speed=SPEED, lang=LANG)
        tail = {"breath": BREATH, "task": TASK_GAP}.get(end, TAIL)
        audio = np.concatenate([silence(sr, LEAD_IN), audio, silence(sr, tail)])
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
        subprocess.run([ff, "-y", "-loglevel", "error", "-loop", "1", "-framerate", "2", "-i", str(png), "-i", str(wav),
                        "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "25",
                        "-c:a", "aac", "-b:a", "128k", "-shortest", str(mp4)], check=True)
        clips.append(mp4)
        print(f"step {i + 1}/{len(steps)} done", flush=True)
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf8")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fname = OUT_NAMES.get(name, f"STA310 - {name}.mp4")
    sys.path.insert(0, "C:/Users/nepet/Documents/Studier/Lektionsverktyg")
    from lesson_paths import out_path  # one lesson folder per video, see lesson_paths.py
    out = out_path(fname)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    print(f"wrote {out}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else "functions", preview="--preview" in sys.argv)
