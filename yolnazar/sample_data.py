"""NAMUNA maʼlumot: sinov uchun toʻqima koʻcha. Haqiqiy koʻcha ham, haqiqiy oʻlchov ham EMAS."""
import math
import random

from .db import create_road
from .geo import split_line

SAMPLE_NAME = "NAMUNA: sinov koʻchasi (toʻqima maʼlumot)"


def _sample_line():
    # Toshkent markazi yaqinida, haqiqiy koʻchaga mos kelmaydigan sunʼiy chiziq (~2,4 km)
    lat0, lon0 = 41.3050, 69.2300
    pts = []
    for i in range(49):
        t = i / 48
        lat = lat0 + 0.004 * math.sin(t * math.pi * 1.2)
        lon = lon0 + 0.028 * t
        pts.append((lat, lon))
    return pts


# Har bir uchastka uchun atributlar (boʻlak raqamlari oraligʻi bilan)
_PROFILES = [
    (1, 5, dict(area_type="urban", speed_limit=60, operating_speed=65, lanes="2", median_type="line",
                roadside_object_left="tree", roadside_distance_left="0_1", roadside_object_right="ditch",
                roadside_distance_right="0_1", sidewalk_left="none", sidewalk_right="informal",
                ped_crossing="none", street_lighting="absent", property_access="commercial",
                aadt="15_40k", ped_flow="26_100", bicycle_flow="1_5", motorcycle_share="1_5",
                bus_stop="yes", delineation="poor")),
    (6, 9, dict(area_type="urban", speed_limit=60, operating_speed=60, lanes="2", median_type="barrier",
                roadside_object_left="pole", roadside_distance_left="1_5", roadside_object_right="tree",
                roadside_distance_right="1_5", sidewalk_left="adjacent", sidewalk_right="adjacent",
                ped_crossing="zebra", street_lighting="present", intersection_type="4_sig",
                aadt="15_40k", ped_flow="100p", bicycle_flow="1_5", motorcycle_share="1_5")),
    (10, 14, dict(area_type="urban", speed_limit=40, operating_speed=45, lanes="1", median_type="line",
                  roadside_object_left="tree", roadside_distance_left="1_5", roadside_object_right="tree",
                  roadside_distance_right="1_5", sidewalk_left="separated", sidewalk_right="separated",
                  ped_crossing="signalised", street_lighting="present", school_zone="school_no_warning",
                  aadt="5_15k", ped_flow="100p", bicycle_flow="6_25", motorcycle_share="none")),
    (15, 19, dict(area_type="urban", speed_limit=70, operating_speed=75, lanes="2", median_type="wide_line",
                  curvature="moderate", roadside_object_left="ditch", roadside_distance_left="0_1",
                  roadside_object_right="rigid", roadside_distance_right="0_1", sidewalk_left="none",
                  sidewalk_right="none", ped_crossing="none", street_lighting="absent",
                  intersection_type="4_unsig", intersection_quality="poor", aadt="15_40k",
                  ped_flow="6_25", bicycle_flow="1_5", motorcycle_share="6_10", road_condition="poor")),
    (20, 99, dict(area_type="rural", speed_limit=80, operating_speed=85, lanes="2", median_type="wide_earth",
                  roadside_object_left="barrier", roadside_distance_left="1_5", roadside_object_right="none",
                  roadside_distance_right="10p", sidewalk_left="none", sidewalk_right="none",
                  street_lighting="absent", shoulder_paved="wide", lane_width="wide",
                  aadt="5_15k", ped_flow="none", bicycle_flow="none", motorcycle_share="1_5")),
]


def create_sample_road():
    rnd = random.Random(42)
    sections = split_line(_sample_line())
    for i, s in enumerate(sections, start=1):
        for a, b, prof in _PROFILES:
            if a <= i <= b:
                s["attributes"] = dict(prof)
                break
        if rnd.random() < 0.25:
            s["attributes"]["property_access"] = rnd.choice(["residential", "commercial"])
        s["coded"] = 1
    rid = create_road(SAMPLE_NAME, "Toshkent (namuna)", "namuna", sections, is_sample=True,
                      notes="Bu toʻqima namunaviy maʼlumot. Haqiqiy koʻcha yoki oʻlchov emas.")
    add_sample_devices(rid)
    return rid


# Namunaviy belgi va chiziqlar: dastur xatolarni qanday topishini koʻrsatish uchun ataylab xato kiritilgan.
# (boʻlak raqami, tur, kod, holat, maʼlumot)
_SAMPLE_DEVICES = [
    (1, "sign", "5.12", "present", dict(side="right", pos_m=40, mount="side", height_m=2.5, offset_m=1.0,
                                         condition="good", visibility_m=120)),
    (1, "marking", "1.5", "present", dict(material="paint", wear_pct=65, dash_m=2, gap_m=6, night_visible="no",
                                           condition="faded")),
    (6, "sign", "5.16.1", "present", dict(side="right", pos_m=50, mount="side", height_m=1.6, offset_m=0.8,
                                           dist_hazard_m=3.0, condition="good", visibility_m=110)),
    (6, "marking", "1.14.1", "present", dict(material="paint", wear_pct=60, crossing_width_m=3.0)),
    (6, "marking", "1.12", "present", dict(material="thermoplastic", wear_pct=10, ref_type="signal_side",
                                            ref_dist_m=2.0)),
    (6, "marking", "1.5", "present", dict(material="thermoplastic", wear_pct=15, dash_m=2, gap_m=6)),
    (10, "sign", "5.16.1", "present", dict(side="right", pos_m=30, mount="side", height_m=2.2, offset_m=1.0,
                                            dist_hazard_m=0.5, obstruction="full", obstruction_cause="vegetation")),
    (10, "marking", "1.14.1", "present", dict(material="cold_plastic", wear_pct=10, crossing_width_m=4.0)),
    (10, "marking", "1.12", "present", dict(material="paint", wear_pct=20, ref_type="signal_side", ref_dist_m=3.5)),
    (10, "marking", "1.5", "present", dict(material="paint", wear_pct=20, dash_m=2, gap_m=6)),
    (10, "sign", "3.24", "present", dict(side="right", pos_m=5, mount="side", height_m=2.2, offset_m=1.0,
                                          shown_value=60)),
    (15, "sign", "2.4", "present", dict(side="right", pos_m=80, mount="side", height_m=2.0, offset_m=1.0,
                                         condition="bent")),
    (15, "sign", "2.1", "present", dict(side="right", pos_m=81, mount="side", height_m=2.0, offset_m=1.0)),
    (15, "marking", "1.11", "present", dict(material="paint", wear_pct=30, dash_m=2, gap_m=1)),
    (20, "sign", "1.11.1", "present", dict(side="right", pos_m=20, mount="side", height_m=2.6, offset_m=1.5,
                                            dist_hazard_m=60, visibility_m=90, retro_colour="white",
                                            retro_value=15)),
    (20, "marking", "1.5", "present", dict(material="paint", wear_pct=40, dash_m=3, gap_m=9)),
    (21, "sign", "1.31.1", "present", dict(side="right", pos_m=30, mount="side", height_m=1.7, offset_m=1.0)),
    (21, "sign", "1.31.1", "present", dict(side="right", pos_m=45, mount="side", height_m=1.7, offset_m=1.0)),
    (21, "marking", "1.1", "missing", {}),
    (22, "sign", "3.20", "present", dict(side="right", pos_m=10, mount="side", height_m=2.0, offset_m=1.0)),
    (22, "sign", "3.24", "present", dict(side="right", pos_m=10, mount="side", height_m=2.0, offset_m=1.0,
                                          shown_value=80)),
    (22, "sign", "1.25", "present", dict(side="right", pos_m=10.5, mount="side", height_m=2.0, offset_m=1.0,
                                          dist_hazard_m=200)),
    (22, "sign", "5.20.1", "present", dict(side="right", pos_m=10.5, mount="side", height_m=2.0, offset_m=3.0,
                                            dist_hazard_m=200)),
    (22, "marking", "1.5", "present", dict(material="paint", wear_pct=20, dash_m=3, gap_m=9)),
]


def add_sample_devices(road_id):
    from . import db
    by_seq = {s["seq"]: s["id"] for s in db.get_sections(road_id)}
    for seq, kind, code, status, data in _SAMPLE_DEVICES:
        if seq in by_seq:
            db.add_device(by_seq[seq], kind, code, status, data)
