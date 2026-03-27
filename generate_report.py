#!/usr/bin/env python3
"""
Apple Health Data Analyzer & Report Generator
Generates a comprehensive HTML health report in Traditional Chinese.
"""

import xml.etree.ElementTree as ET
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import json
import os
import math
import statistics
import argparse

# ─────────────────────────────────────────────
# CLI Arguments
# ─────────────────────────────────────────────
parser = argparse.ArgumentParser(
    description='Apple Health 資料分析與報告產生器',
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog="""
範例:
  python3 generate_report.py                  # 自動偵測最佳時間粒度
  python3 generate_report.py -g week          # 以週為單位
  python3 generate_report.py -g month         # 以月為單位
  python3 generate_report.py -g quarter       # 以季為單位
  python3 generate_report.py -g day           # 以日為單位
""")
parser.add_argument('-g', '--granularity',
    choices=['auto', 'day', 'week', 'month', 'quarter'],
    default='auto',
    help='時間粒度 (預設: auto，依資料時間跨度自動選擇)')
args = parser.parse_args()

# ─────────────────────────────────────────────
# Phase 1: Stream-parse XML and aggregate data
# ─────────────────────────────────────────────

XML_FILE = os.path.join(os.path.dirname(__file__), '輸出.xml')

# Aggregation containers
monthly_hr = defaultdict(list)           # month -> [bpm values]
daily_resting_hr = {}                    # date -> bpm
monthly_resting_hr = defaultdict(list)
monthly_hrv = defaultdict(list)          # month -> [ms values]
daily_steps = defaultdict(float)         # date -> total steps
daily_distance = defaultdict(float)      # date -> total km
daily_flights = defaultdict(float)       # date -> total flights
daily_exercise_min = defaultdict(float)  # date -> total exercise minutes
monthly_spo2 = defaultdict(list)         # month -> [% values]
monthly_resp_rate = defaultdict(list)    # month -> [breaths/min]
vo2max_timeline = []                     # [(date, value)]
body_mass_timeline = []                  # [(date, kg)]
height_records = []                      # [(date, cm)]
bp_records = {'systolic': [], 'diastolic': []}  # [(date, mmHg)]
blood_glucose = []                       # [(date, mg/dL)]
waist_circ = []                          # [(date, cm)]
walking_steadiness = []                  # [(date, %)]
hr_recovery = []                         # [(date, bpm_drop)]
six_min_walk = []                        # [(date, meters)]
sleep_records = []                       # [(start_dt, end_dt, value_type)]
wrist_temp = defaultdict(list)           # month -> [degC]
sleep_breathing_dist = defaultdict(list) # month -> [count]
mindful_sessions = defaultdict(float)    # month -> total minutes
daily_daylight = defaultdict(float)      # date -> total minutes
workout_records = []                     # [{type, duration_min, distance_km, calories, date}]
activity_summaries = []                  # [{date, cal, cal_goal, exercise, exercise_goal, stand, stand_goal}]
high_hr_events = []                      # [(start_date, end_date)]
low_hr_events = []                       # [(start_date, end_date)]
low_cardio_events = []
monthly_walking_speed = defaultdict(list)  # month -> [km/hr]
monthly_step_length = defaultdict(list)    # month -> [cm]
monthly_double_support = defaultdict(list) # month -> [%]
handwashing_count = Counter()              # month -> count
monthly_audio_exposure = defaultdict(list)  # month -> [dB]
monthly_headphone_exposure = defaultdict(list)  # month -> [dB]
monthly_running_power = defaultdict(list)  # month -> [W]
monthly_running_speed = defaultdict(list)   # month -> [km/hr]
monthly_running_stride = defaultdict(list)  # month -> [m]
monthly_running_oscillation = defaultdict(list)  # month -> [cm]
monthly_running_ground_contact = defaultdict(list)  # month -> [ms]
monthly_walking_asymmetry = defaultdict(list)  # month -> [%]
monthly_stair_ascent_speed = defaultdict(list)  # month -> [m/s]
monthly_stair_descent_speed = defaultdict(list) # month -> [m/s]
monthly_walking_hr_avg = defaultdict(list)  # month -> [bpm]
daily_basal_energy = defaultdict(float)     # date -> Cal
monthly_cycling_distance = defaultdict(list) # month -> [km]
monthly_physical_effort = defaultdict(list)  # month -> [score]
sleep_duration_goal = 7.0  # default, will update
ecg_data = None
ecg_window_mv = []
daily_active_energy = defaultdict(float)       # date -> Cal
daily_stand_time = defaultdict(float)          # date -> minutes
monthly_sound_reduction = defaultdict(list)    # month -> [dBASPL]
audio_exposure_events = Counter()              # month -> count
vision_prescriptions = []                      # [{type, date}]
workout_event_counts = Counter()               # event_type -> count
stand_hour_by_hour = Counter()                 # hour (0-23) -> stood count
stand_hour_total = Counter()                   # hour (0-23) -> total count

# --- New metrics: Body Composition ---
body_fat_timeline = []                         # [(date, %)]
lean_body_mass_timeline = []                   # [(date, kg)]
body_temp_records = []                         # [(date, °C)]

# --- New metrics: Cardiac Alerts ---
irregular_rhythm_events = []                   # [(date,)]
monthly_afib_burden = defaultdict(list)        # day -> [% values]

# --- New metrics: Swimming ---
daily_swimming_distance = defaultdict(float)   # date -> m
daily_swimming_strokes = defaultdict(float)    # date -> count

# --- New metrics: Move Time ---
daily_move_time = defaultdict(float)           # date -> minutes

# --- New metrics: Falls ---
fall_events = []                               # [(date,)]

# --- New metrics: Toothbrushing ---
toothbrushing_count = Counter()                # day -> count

# --- New metrics: Nutrition ---
daily_dietary_energy = defaultdict(float)      # date -> Cal
daily_dietary_water = defaultdict(float)       # date -> mL
daily_dietary_protein = defaultdict(float)     # date -> g
daily_dietary_carbs = defaultdict(float)       # date -> g
daily_dietary_fat = defaultdict(float)         # date -> g
daily_dietary_sugar = defaultdict(float)       # date -> g
daily_dietary_fiber = defaultdict(float)       # date -> g
daily_dietary_sodium = defaultdict(float)      # date -> mg
daily_dietary_caffeine = defaultdict(float)    # date -> mg
daily_dietary_cholesterol = defaultdict(float) # date -> mg
daily_dietary_vitamin_a = defaultdict(float)   # date -> mcg
daily_dietary_vitamin_b6 = defaultdict(float)  # date -> mg
daily_dietary_vitamin_b12 = defaultdict(float) # date -> mcg
daily_dietary_vitamin_c = defaultdict(float)   # date -> mg
daily_dietary_vitamin_d = defaultdict(float)   # date -> mcg
daily_dietary_vitamin_e = defaultdict(float)   # date -> mg
daily_dietary_vitamin_k = defaultdict(float)   # date -> mcg
daily_dietary_folate = defaultdict(float)      # date -> mcg
daily_dietary_calcium = defaultdict(float)     # date -> mg
daily_dietary_iron = defaultdict(float)        # date -> mg
daily_dietary_potassium = defaultdict(float)   # date -> mg
daily_dietary_magnesium = defaultdict(float)   # date -> mg
daily_dietary_zinc = defaultdict(float)        # date -> mg
daily_dietary_selenium = defaultdict(float)    # date -> mcg

# --- New metrics: Cycling Advanced ---
monthly_cycling_speed = defaultdict(list)      # day -> [km/hr]
monthly_cycling_power = defaultdict(list)      # day -> [W]
monthly_cycling_cadence = defaultdict(list)    # day -> [rpm]
cycling_ftp_timeline = []                      # [(date, W)]

# --- New metrics: UV & Perfusion ---
daily_uv_exposure = defaultdict(float)         # date -> index
monthly_perfusion_index = defaultdict(list)    # day -> [%]

# --- New metrics: Reproductive Health ---
menstrual_flow_records = []                    # [(date, value_str)]
cervical_mucus_records = []                    # [(date, value_str)]
ovulation_test_records = []                    # [(date, value_str)]
sexual_activity_records = []                   # [(date, value_str)]
intermenstrual_bleeding_records = []           # [(date,)]
contraceptive_records = []                     # [(date, value_str)]
pregnancy_test_records = []                    # [(date, value_str)]
progesterone_test_records = []                 # [(date, value_str)]
monthly_basal_body_temp = defaultdict(list)    # day -> [°C]

# --- New metrics: Pulmonary ---
monthly_fev1 = defaultdict(list)              # day -> [L]
monthly_fvc = defaultdict(list)               # day -> [L]
monthly_pef = defaultdict(list)               # day -> [L/min]

# --- New metrics: Other Clinical ---
monthly_eda = defaultdict(list)               # day -> [μS]
blood_alcohol_records = []                     # [(date, %)]
inhaler_usage_count = Counter()                # day -> count

# --- New metrics: Water Sports / Diving ---
monthly_water_temp = defaultdict(list)         # day -> [°C]
monthly_underwater_depth = defaultdict(list)   # day -> [m]

# --- New metrics: Snow Sports ---
daily_snow_sports_distance = defaultdict(float)  # date -> km
monthly_xc_skiing_speed = defaultdict(list)      # day -> [km/hr]

# --- New metrics: Sleep (additional) ---
monthly_sleeping_resp_rate = defaultdict(list)   # day -> [breaths/min]

# --- New metrics: Additional Distance/Speed ---
daily_xc_skiing_distance = defaultdict(float)    # date -> km
daily_paddle_distance = defaultdict(float)       # date -> km
daily_rowing_distance = defaultdict(float)       # date -> km
daily_skating_distance = defaultdict(float)      # date -> km
daily_wheelchair_distance = defaultdict(float)   # date -> km
daily_push_count = defaultdict(float)            # date -> count
monthly_paddle_speed = defaultdict(list)         # day -> [km/hr]
monthly_rowing_speed = defaultdict(list)         # day -> [km/hr]

# --- New metrics: Additional Fitness ---
monthly_workout_effort_score = defaultdict(list) # day -> [score]
daily_nike_fuel = defaultdict(float)             # date -> points

# --- New metrics: Additional Dietary ---
daily_dietary_biotin = defaultdict(float)        # date -> mcg
daily_dietary_chloride = defaultdict(float)      # date -> mg
daily_dietary_chromium = defaultdict(float)      # date -> mcg
daily_dietary_copper = defaultdict(float)        # date -> mg
daily_dietary_fat_mono = defaultdict(float)      # date -> g
daily_dietary_fat_poly = defaultdict(float)      # date -> g
daily_dietary_fat_sat = defaultdict(float)       # date -> g
daily_dietary_iodine = defaultdict(float)        # date -> mcg
daily_dietary_manganese = defaultdict(float)     # date -> mg
daily_dietary_molybdenum = defaultdict(float)    # date -> mcg
daily_dietary_niacin = defaultdict(float)        # date -> mg
daily_dietary_pantothenic = defaultdict(float)   # date -> mg
daily_dietary_phosphorus = defaultdict(float)    # date -> mg
daily_dietary_riboflavin = defaultdict(float)    # date -> mg
daily_dietary_thiamin = defaultdict(float)       # date -> mg

# --- New metrics: Medical ---
insulin_delivery_records = []                    # [(date, units)]
daily_alcoholic_beverages = defaultdict(float)   # date -> count

# --- New metrics: Symptoms (category counters) ---
symptom_counts = defaultdict(lambda: Counter())  # symptom_name -> {day -> count}
SYMPTOM_TYPES = {
    'HKCategoryTypeIdentifierAbdominalCramps': '腹部痙攣',
    'HKCategoryTypeIdentifierBloating': '腹脹',
    'HKCategoryTypeIdentifierConstipation': '便秘',
    'HKCategoryTypeIdentifierDiarrhea': '腹瀉',
    'HKCategoryTypeIdentifierHeartburn': '胃灼熱',
    'HKCategoryTypeIdentifierNausea': '噁心',
    'HKCategoryTypeIdentifierVomiting': '嘔吐',
    'HKCategoryTypeIdentifierAppetiteChanges': '食慾變化',
    'HKCategoryTypeIdentifierChills': '畏寒',
    'HKCategoryTypeIdentifierDizziness': '頭暈',
    'HKCategoryTypeIdentifierFainting': '暈厥',
    'HKCategoryTypeIdentifierFatigue': '疲倦',
    'HKCategoryTypeIdentifierFever': '發燒',
    'HKCategoryTypeIdentifierGeneralizedBodyAche': '全身痠痛',
    'HKCategoryTypeIdentifierHotFlashes': '潮熱',
    'HKCategoryTypeIdentifierChestTightnessOrPain': '胸悶或胸痛',
    'HKCategoryTypeIdentifierCoughing': '咳嗽',
    'HKCategoryTypeIdentifierRapidPoundingOrFlutteringHeartbeat': '心悸',
    'HKCategoryTypeIdentifierShortnessOfBreath': '呼吸急促',
    'HKCategoryTypeIdentifierSkippedHeartbeat': '心跳漏拍',
    'HKCategoryTypeIdentifierWheezing': '喘鳴',
    'HKCategoryTypeIdentifierLowerBackPain': '下背痛',
    'HKCategoryTypeIdentifierHeadache': '頭痛',
    'HKCategoryTypeIdentifierMemoryLapse': '記憶力衰退',
    'HKCategoryTypeIdentifierMoodChanges': '情緒變化',
    'HKCategoryTypeIdentifierLossOfSmell': '嗅覺喪失',
    'HKCategoryTypeIdentifierLossOfTaste': '味覺喪失',
    'HKCategoryTypeIdentifierRunnyNose': '流鼻涕',
    'HKCategoryTypeIdentifierSoreThroat': '喉嚨痛',
    'HKCategoryTypeIdentifierSinusCongestion': '鼻竇充血',
    'HKCategoryTypeIdentifierBreastPain': '乳房疼痛',
    'HKCategoryTypeIdentifierPelvicPain': '骨盆痛',
    'HKCategoryTypeIdentifierVaginalDryness': '陰道乾燥',
    'HKCategoryTypeIdentifierAcne': '痤瘡',
    'HKCategoryTypeIdentifierDrySkin': '皮膚乾燥',
    'HKCategoryTypeIdentifierHairLoss': '掉髮',
    'HKCategoryTypeIdentifierNightSweats': '夜間盜汗',
    'HKCategoryTypeIdentifierSleepChanges': '睡眠變化',
    'HKCategoryTypeIdentifierBladderIncontinence': '膀胱失禁',
}

# --- New metrics: Additional Events ---
environmental_audio_exposure_events = Counter()  # day -> count
headphone_audio_exposure_events = Counter()      # day -> count
hypertension_events = []                         # [(date,)]
walking_steadiness_events = []                   # [(date,)]

# --- New metrics: Additional Reproductive ---
pregnancy_records = []                           # [(date, value_str)]
lactation_records = []                           # [(date, value_str)]
infrequent_menstrual_records = []                # [(date,)]
irregular_menstrual_records = []                 # [(date,)]
persistent_intermenstrual_records = []           # [(date,)]
prolonged_menstrual_records = []                 # [(date,)]

# Personal info (will be populated from <Me> element)
personal_info = {
    'dob': None,
    'sex': None,
    'blood_type': None,
    'skin_type': None,
    'wheelchair': None,
    'move_mode': None,
}

# Sex mapping
sex_map = {
    'HKBiologicalSexMale': '男',
    'HKBiologicalSexFemale': '女',
    'HKBiologicalSexOther': '其他',
    'HKBiologicalSexNotSet': '未設定',
}

# Blood type mapping
blood_type_map = {
    'HKBloodTypeAPositive': 'A+', 'HKBloodTypeANegative': 'A-',
    'HKBloodTypeBPositive': 'B+', 'HKBloodTypeBNegative': 'B-',
    'HKBloodTypeABPositive': 'AB+', 'HKBloodTypeABNegative': 'AB-',
    'HKBloodTypeOPositive': 'O+', 'HKBloodTypeONegative': 'O-',
    'HKBloodTypeNotSet': '未設定',
}

# Skin type mapping
skin_type_map = {
    'HKFitzpatrickSkinTypeI': 'I（極白皙）',
    'HKFitzpatrickSkinTypeII': 'II（白皙）',
    'HKFitzpatrickSkinTypeIII': 'III（淺棕）',
    'HKFitzpatrickSkinTypeIV': 'IV（中棕）',
    'HKFitzpatrickSkinTypeV': 'V（深棕）',
    'HKFitzpatrickSkinTypeVI': 'VI（深黑）',
    'HKFitzpatrickSkinTypeNotSet': '未設定',
}

# Wheelchair mapping
wheelchair_map = {
    'HKWheelchairUseYes': '是',
    'HKWheelchairUseNo': '否',
    'HKWheelchairUseNotSet': '未設定',
}

# Helper: parse date string to datetime
def parse_date(s):
    try:
        return datetime.strptime(s[:19], '%Y-%m-%d %H:%M:%S')
    except:
        return None

def date_to_month(dt):
    return f"{dt.year}-{dt.month:02d}"

def date_to_week(dt):
    yr, wk, _ = dt.isocalendar()
    return f"{yr}-W{wk:02d}"

def date_to_quarter(dt):
    q = (dt.month - 1) // 3 + 1
    return f"{dt.year}-Q{q}"

def date_to_day(dt):
    return f"{dt.year}-{dt.month:02d}-{dt.day:02d}"

def rebucket(daily_dict, granularity):
    """Re-aggregate a day-keyed dict {day_str: [values]} into chosen granularity."""
    result = defaultdict(list)
    for day_key, values in daily_dict.items():
        if granularity == 'day':
            bucket = day_key
        elif granularity == 'week':
            dt = datetime.strptime(day_key, '%Y-%m-%d')
            bucket = date_to_week(dt)
        elif granularity == 'quarter':
            dt = datetime.strptime(day_key, '%Y-%m-%d')
            bucket = date_to_quarter(dt)
        else:  # month
            bucket = day_key[:7]
        result[bucket].extend(values)
    return dict(result)

def rebucket_scalar(daily_dict, granularity):
    """Re-aggregate a day-keyed dict {day_str: scalar} into chosen granularity (as lists)."""
    result = defaultdict(list)
    for day_key, value in daily_dict.items():
        if granularity == 'day':
            bucket = day_key
        elif granularity == 'week':
            dt = datetime.strptime(day_key, '%Y-%m-%d')
            bucket = date_to_week(dt)
        elif granularity == 'quarter':
            dt = datetime.strptime(day_key, '%Y-%m-%d')
            bucket = date_to_quarter(dt)
        else:
            bucket = day_key[:7]
        result[bucket].append(value)
    return dict(result)

# Determine sleep night: anything before 18:00 belongs to previous day's night
def sleep_night(dt):
    if dt.hour < 18:
        d = dt - timedelta(days=1)
    else:
        d = dt
    return date_to_day(d)

print("Phase 1: Parsing Apple Health XML (this may take a few minutes)...")

context = ET.iterparse(XML_FILE, events=('start', 'end'))
record_count = 0
_pending_workout_stats = {}  # accumulates WorkoutStatistics before parent Workout closes
_pending_vision = None  # buffer VisionPrescription child data from start events

export_date = None

for event, elem in context:
    # Capture VisionPrescription child attributes on 'start' (cleared before parent 'end')
    if event == 'start':
        if elem.tag == 'VisionPrescription':
            _pending_vision = {
                'type': elem.get('type', ''),
                'date': elem.get('dateIssued', ''),
                'right': {}, 'left': {},
            }
        elif _pending_vision is not None:
            if elem.tag == 'RightEye':
                _pending_vision['right'] = dict(elem.attrib)
            elif elem.tag == 'LeftEye':
                _pending_vision['left'] = dict(elem.attrib)
        continue  # Only process 'end' events for everything else

    if elem.tag == 'ExportDate':
        export_date = elem.get('value', '')
        elem.clear()
        continue

    if elem.tag == 'Me':
        personal_info['dob'] = elem.get('HKCharacteristicTypeIdentifierDateOfBirth')
        personal_info['sex'] = sex_map.get(elem.get('HKCharacteristicTypeIdentifierBiologicalSex', ''), '未設定')
        personal_info['blood_type'] = blood_type_map.get(elem.get('HKCharacteristicTypeIdentifierBloodType', ''), '未設定')
        personal_info['skin_type'] = skin_type_map.get(elem.get('HKCharacteristicTypeIdentifierFitzpatrickSkinType', ''), None)
        personal_info['wheelchair'] = wheelchair_map.get(elem.get('HKCharacteristicTypeIdentifierWheelchairUse', ''), None)
        personal_info['move_mode'] = elem.get('HKCharacteristicTypeIdentifierActivityMoveMode', None)
        elem.clear()
        continue

    if elem.tag == 'Record':
        rtype = elem.get('type')
        value_str = elem.get('value')
        start_str = elem.get('startDate')
        end_str = elem.get('endDate')
        unit = elem.get('unit', '')

        dt = parse_date(start_str) if start_str else None
        if dt is None:
            elem.clear()
            continue

        month = date_to_day(dt)  # collect at daily granularity; rebucketed after parsing
        day = date_to_day(dt)

        try:
            value = float(value_str) if value_str and value_str.replace('.','',1).replace('-','',1).isdigit() else None
        except (ValueError, TypeError):
            value = None

        if rtype == 'HKQuantityTypeIdentifierHeartRate' and value:
            monthly_hr[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierRestingHeartRate' and value:
            monthly_resting_hr[month].append(value)
            daily_resting_hr[day] = value

        elif rtype == 'HKQuantityTypeIdentifierHeartRateVariabilitySDNN' and value:
            monthly_hrv[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierStepCount' and value:
            daily_steps[day] += value

        elif rtype == 'HKQuantityTypeIdentifierDistanceWalkingRunning' and value:
            daily_distance[day] += value  # km

        elif rtype == 'HKQuantityTypeIdentifierFlightsClimbed' and value:
            daily_flights[day] += value

        elif rtype == 'HKQuantityTypeIdentifierAppleExerciseTime' and value:
            daily_exercise_min[day] += value

        elif rtype == 'HKQuantityTypeIdentifierOxygenSaturation' and value:
            monthly_spo2[month].append(value * 100)  # convert fraction to %

        elif rtype == 'HKQuantityTypeIdentifierRespiratoryRate' and value:
            monthly_resp_rate[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierVO2Max' and value:
            vo2max_timeline.append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierBodyMass' and value:
            body_mass_timeline.append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierHeight' and value:
            height_records.append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierBloodPressureSystolic' and value:
            bp_records['systolic'].append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierBloodPressureDiastolic' and value:
            bp_records['diastolic'].append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierBloodGlucose' and value:
            # Convert mmol/L to mg/dL if needed (Apple Health may store in either unit)
            if unit == 'mmol/L' or unit == 'mmol<180.0156>/l':
                value = value * 18.016
            blood_glucose.append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierWaistCircumference' and value:
            waist_circ.append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierAppleWalkingSteadiness' and value:
            walking_steadiness.append((day, value * 100))

        elif rtype == 'HKQuantityTypeIdentifierHeartRateRecoveryOneMinute' and value:
            hr_recovery.append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierSixMinuteWalkTestDistance' and value:
            six_min_walk.append((day, value))

        elif rtype == 'HKCategoryTypeIdentifierSleepAnalysis' and value_str:
            end_dt = parse_date(end_str) if end_str else None
            if end_dt:
                sleep_records.append((dt, end_dt, value_str))

        elif rtype == 'HKQuantityTypeIdentifierAppleSleepingWristTemperature' and value:
            wrist_temp[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierAppleSleepingBreathingDisturbances' and value:
            sleep_breathing_dist[month].append(value)

        elif rtype == 'HKCategoryTypeIdentifierMindfulSession':
            end_dt = parse_date(end_str) if end_str else None
            if end_dt:
                minutes = (end_dt - dt).total_seconds() / 60
                mindful_sessions[month] += minutes

        elif rtype == 'HKQuantityTypeIdentifierTimeInDaylight' and value:
            daily_daylight[day] += value  # minutes

        elif rtype == 'HKCategoryTypeIdentifierHighHeartRateEvent':
            end_dt = parse_date(end_str) if end_str else None
            high_hr_events.append((dt, end_dt))

        elif rtype == 'HKCategoryTypeIdentifierLowHeartRateEvent':
            end_dt = parse_date(end_str) if end_str else None
            low_hr_events.append((dt, end_dt))

        elif rtype == 'HKCategoryTypeIdentifierLowCardioFitnessEvent':
            low_cardio_events.append(dt)

        elif rtype == 'HKQuantityTypeIdentifierWalkingSpeed' and value:
            monthly_walking_speed[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierWalkingStepLength' and value:
            monthly_step_length[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierWalkingDoubleSupportPercentage' and value:
            monthly_double_support[month].append(value * 100)

        elif rtype == 'HKCategoryTypeIdentifierHandwashingEvent':
            handwashing_count[month] += 1

        elif rtype == 'HKQuantityTypeIdentifierEnvironmentalAudioExposure' and value:
            monthly_audio_exposure[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierHeadphoneAudioExposure' and value:
            monthly_headphone_exposure[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierRunningPower' and value:
            monthly_running_power[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierRunningSpeed' and value:
            monthly_running_speed[month].append(value)  # already km/hr

        elif rtype == 'HKQuantityTypeIdentifierRunningStrideLength' and value:
            monthly_running_stride[month].append(value * 100)  # m to cm

        elif rtype == 'HKQuantityTypeIdentifierRunningVerticalOscillation' and value:
            monthly_running_oscillation[month].append(value)  # cm

        elif rtype == 'HKQuantityTypeIdentifierRunningGroundContactTime' and value:
            monthly_running_ground_contact[month].append(value)  # ms

        elif rtype == 'HKQuantityTypeIdentifierWalkingAsymmetryPercentage' and value is not None:
            monthly_walking_asymmetry[month].append(value * 100)  # fraction to %

        elif rtype == 'HKQuantityTypeIdentifierStairAscentSpeed' and value:
            monthly_stair_ascent_speed[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierStairDescentSpeed' and value:
            monthly_stair_descent_speed[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierWalkingHeartRateAverage' and value:
            monthly_walking_hr_avg[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierBasalEnergyBurned' and value:
            daily_basal_energy[day] += value

        elif rtype == 'HKQuantityTypeIdentifierDistanceCycling' and value:
            monthly_cycling_distance[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierPhysicalEffort' and value:
            monthly_physical_effort[month].append(value)

        elif rtype == 'HKQuantityTypeIdentifierActiveEnergyBurned' and value:
            daily_active_energy[day] += value

        elif rtype == 'HKQuantityTypeIdentifierAppleStandTime' and value:
            daily_stand_time[day] += value

        elif rtype == 'HKQuantityTypeIdentifierEnvironmentalSoundReduction' and value:
            monthly_sound_reduction[month].append(value)

        elif rtype == 'HKCategoryTypeIdentifierAudioExposureEvent':
            audio_exposure_events[month] += 1

        elif rtype == 'HKCategoryTypeIdentifierAppleStandHour':
            hour = dt.hour
            stand_hour_total[hour] += 1
            if value_str and 'Stood' in value_str:
                stand_hour_by_hour[hour] += 1

        # --- New: Body Composition ---
        elif rtype == 'HKQuantityTypeIdentifierBodyFatPercentage' and value:
            body_fat_timeline.append((day, value * 100))  # fraction to %

        elif rtype == 'HKQuantityTypeIdentifierLeanBodyMass' and value:
            lean_body_mass_timeline.append((day, value))

        elif rtype == 'HKQuantityTypeIdentifierBodyTemperature' and value:
            body_temp_records.append((day, value))

        # --- New: Cardiac Alerts ---
        elif rtype == 'HKCategoryTypeIdentifierIrregularHeartRhythmEvent':
            irregular_rhythm_events.append((day,))

        elif rtype == 'HKQuantityTypeIdentifierAtrialFibrillationBurden' and value:
            monthly_afib_burden[month].append(value * 100)  # fraction to %

        # --- New: Swimming ---
        elif rtype == 'HKQuantityTypeIdentifierDistanceSwimming' and value:
            daily_swimming_distance[day] += value  # meters

        elif rtype == 'HKQuantityTypeIdentifierSwimmingStrokeCount' and value:
            daily_swimming_strokes[day] += value

        # --- New: Move Time ---
        elif rtype == 'HKQuantityTypeIdentifierAppleMoveTime' and value:
            daily_move_time[day] += value

        # --- New: Falls ---
        elif rtype == 'HKQuantityTypeIdentifierNumberOfTimesFallen' and value:
            for _ in range(int(value)):
                fall_events.append((day,))

        # --- New: Toothbrushing ---
        elif rtype == 'HKCategoryTypeIdentifierToothbrushingEvent':
            toothbrushing_count[day] += 1

        # --- New: Nutrition ---
        elif rtype == 'HKQuantityTypeIdentifierDietaryEnergyConsumed' and value:
            daily_dietary_energy[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryWater' and value:
            daily_dietary_water[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryProtein' and value:
            daily_dietary_protein[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryCarbohydrates' and value:
            daily_dietary_carbs[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryFatTotal' and value:
            daily_dietary_fat[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietarySugar' and value:
            daily_dietary_sugar[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryFiber' and value:
            daily_dietary_fiber[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietarySodium' and value:
            daily_dietary_sodium[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryCaffeine' and value:
            daily_dietary_caffeine[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryCholesterol' and value:
            daily_dietary_cholesterol[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryVitaminA' and value:
            daily_dietary_vitamin_a[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryVitaminB6' and value:
            daily_dietary_vitamin_b6[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryVitaminB12' and value:
            daily_dietary_vitamin_b12[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryVitaminC' and value:
            daily_dietary_vitamin_c[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryVitaminD' and value:
            daily_dietary_vitamin_d[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryVitaminE' and value:
            daily_dietary_vitamin_e[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryVitaminK' and value:
            daily_dietary_vitamin_k[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryFolate' and value:
            daily_dietary_folate[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryCalcium' and value:
            daily_dietary_calcium[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryIron' and value:
            daily_dietary_iron[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryPotassium' and value:
            daily_dietary_potassium[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryMagnesium' and value:
            daily_dietary_magnesium[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryZinc' and value:
            daily_dietary_zinc[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietarySelenium' and value:
            daily_dietary_selenium[day] += value

        # --- New: Cycling Advanced ---
        elif rtype == 'HKQuantityTypeIdentifierCyclingSpeed' and value:
            monthly_cycling_speed[month].append(value * 3.6 if unit == 'm/s' else value)
        elif rtype == 'HKQuantityTypeIdentifierCyclingPower' and value:
            monthly_cycling_power[month].append(value)
        elif rtype == 'HKQuantityTypeIdentifierCyclingCadence' and value:
            monthly_cycling_cadence[month].append(value)
        elif rtype == 'HKQuantityTypeIdentifierCyclingFunctionalThresholdPower' and value:
            cycling_ftp_timeline.append((day, value))

        # --- New: UV & Perfusion ---
        elif rtype == 'HKQuantityTypeIdentifierUVExposure' and value:
            daily_uv_exposure[day] += value
        elif rtype == 'HKQuantityTypeIdentifierPeripheralPerfusionIndex' and value:
            monthly_perfusion_index[month].append(value * 100)  # fraction to %

        # --- New: Reproductive Health ---
        elif rtype == 'HKCategoryTypeIdentifierMenstrualFlow':
            menstrual_flow_records.append((day, value_str or ''))
        elif rtype == 'HKCategoryTypeIdentifierCervicalMucusQuality':
            cervical_mucus_records.append((day, value_str or ''))
        elif rtype == 'HKCategoryTypeIdentifierOvulationTestResult':
            ovulation_test_records.append((day, value_str or ''))
        elif rtype == 'HKCategoryTypeIdentifierSexualActivity':
            sexual_activity_records.append((day, value_str or ''))
        elif rtype == 'HKCategoryTypeIdentifierIntermenstrualBleeding':
            intermenstrual_bleeding_records.append((day,))
        elif rtype == 'HKCategoryTypeIdentifierContraceptive':
            contraceptive_records.append((day, value_str or ''))
        elif rtype == 'HKCategoryTypeIdentifierPregnancyTestResult':
            pregnancy_test_records.append((day, value_str or ''))
        elif rtype == 'HKCategoryTypeIdentifierProgesteroneTestResult':
            progesterone_test_records.append((day, value_str or ''))
        elif rtype == 'HKQuantityTypeIdentifierBasalBodyTemperature' and value:
            monthly_basal_body_temp[month].append(value)

        # --- New: Pulmonary ---
        elif rtype == 'HKQuantityTypeIdentifierForcedExpiratoryVolume1' and value:
            monthly_fev1[month].append(value)
        elif rtype == 'HKQuantityTypeIdentifierForcedVitalCapacity' and value:
            monthly_fvc[month].append(value)
        elif rtype == 'HKQuantityTypeIdentifierPeakExpiratoryFlowRate' and value:
            monthly_pef[month].append(value)

        # --- New: Other Clinical ---
        elif rtype == 'HKQuantityTypeIdentifierElectrodermalActivity' and value:
            monthly_eda[month].append(value)
        elif rtype == 'HKQuantityTypeIdentifierBloodAlcoholContent' and value:
            blood_alcohol_records.append((day, value * 100))  # fraction to %
        elif rtype == 'HKQuantityTypeIdentifierInhalerUsage' and value:
            inhaler_usage_count[day] += int(value)

        # --- New: Water Sports / Diving ---
        elif rtype == 'HKQuantityTypeIdentifierWaterTemperature' and value:
            monthly_water_temp[month].append(value)
        elif rtype == 'HKQuantityTypeIdentifierUnderwaterDepth' and value:
            monthly_underwater_depth[month].append(value)

        # --- New: Snow Sports ---
        elif rtype == 'HKQuantityTypeIdentifierDistanceDownhillSnowSports' and value:
            daily_snow_sports_distance[day] += value
        elif rtype == 'HKQuantityTypeIdentifierCrossCountrySkiingSpeed' and value:
            monthly_xc_skiing_speed[month].append(value * 3.6 if unit == 'm/s' else value)

        # --- New: Sleep (additional) ---
        elif rtype == 'HKQuantityTypeIdentifierAppleSleepingRespiratoryRate' and value:
            monthly_sleeping_resp_rate[month].append(value)

        # --- New: Additional Distance/Speed ---
        elif rtype == 'HKQuantityTypeIdentifierDistanceCrossCountrySkiing' and value:
            daily_xc_skiing_distance[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDistancePaddleSports' and value:
            daily_paddle_distance[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDistanceRowing' and value:
            daily_rowing_distance[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDistanceSkatingSports' and value:
            daily_skating_distance[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDistanceWheelchair' and value:
            daily_wheelchair_distance[day] += value
        elif rtype == 'HKQuantityTypeIdentifierPushCount' and value:
            daily_push_count[day] += value
        elif rtype == 'HKQuantityTypeIdentifierPaddleSportsSpeed' and value:
            monthly_paddle_speed[month].append(value * 3.6 if unit == 'm/s' else value)
        elif rtype == 'HKQuantityTypeIdentifierRowingSpeed' and value:
            monthly_rowing_speed[month].append(value * 3.6 if unit == 'm/s' else value)

        # --- New: Additional Fitness ---
        elif rtype in ('HKQuantityTypeIdentifierEstimatedWorkoutEffortScore', 'HKQuantityTypeIdentifierWorkoutEffortScore') and value:
            monthly_workout_effort_score[month].append(value)
        elif rtype == 'HKQuantityTypeIdentifierNikeFuel' and value:
            daily_nike_fuel[day] += value

        # --- New: Additional Dietary ---
        elif rtype == 'HKQuantityTypeIdentifierDietaryBiotin' and value:
            daily_dietary_biotin[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryChloride' and value:
            daily_dietary_chloride[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryChromium' and value:
            daily_dietary_chromium[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryCopper' and value:
            daily_dietary_copper[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryFatMonounsaturated' and value:
            daily_dietary_fat_mono[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryFatPolyunsaturated' and value:
            daily_dietary_fat_poly[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryFatSaturated' and value:
            daily_dietary_fat_sat[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryIodine' and value:
            daily_dietary_iodine[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryManganese' and value:
            daily_dietary_manganese[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryMolybdenum' and value:
            daily_dietary_molybdenum[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryNiacin' and value:
            daily_dietary_niacin[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryPantothenicAcid' and value:
            daily_dietary_pantothenic[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryPhosphorus' and value:
            daily_dietary_phosphorus[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryRiboflavin' and value:
            daily_dietary_riboflavin[day] += value
        elif rtype == 'HKQuantityTypeIdentifierDietaryThiamin' and value:
            daily_dietary_thiamin[day] += value
        elif rtype == 'HKQuantityTypeIdentifierBodyMassIndex' and value:
            pass  # Already computed from height/weight; skip to avoid duplicate

        # --- New: Medical ---
        elif rtype == 'HKQuantityTypeIdentifierInsulinDelivery' and value:
            insulin_delivery_records.append((day, value))
        elif rtype == 'HKQuantityTypeIdentifierNumberOfAlcoholicBeverages' and value:
            daily_alcoholic_beverages[day] += value

        # --- New: Symptoms (batch handler) ---
        elif rtype in SYMPTOM_TYPES:
            symptom_counts[rtype][day] += 1

        # --- New: Additional Events ---
        elif rtype == 'HKCategoryTypeIdentifierEnvironmentalAudioExposureEvent':
            environmental_audio_exposure_events[day] += 1
        elif rtype == 'HKCategoryTypeIdentifierHeadphoneAudioExposureEvent':
            headphone_audio_exposure_events[day] += 1
        elif rtype == 'HKCategoryTypeIdentifierHypertensionEvent':
            hypertension_events.append((day,))
        elif rtype == 'HKCategoryTypeIdentifierAppleWalkingSteadinessEvent':
            walking_steadiness_events.append((day,))

        # --- New: Additional Reproductive ---
        elif rtype == 'HKCategoryTypeIdentifierPregnancy':
            pregnancy_records.append((day, value_str or ''))
        elif rtype == 'HKCategoryTypeIdentifierLactation':
            lactation_records.append((day, value_str or ''))
        elif rtype == 'HKCategoryTypeIdentifierInfrequentMenstrualCycles':
            infrequent_menstrual_records.append((day,))
        elif rtype == 'HKCategoryTypeIdentifierIrregularMenstrualCycles':
            irregular_menstrual_records.append((day,))
        elif rtype == 'HKCategoryTypeIdentifierPersistentIntermenstrualBleeding':
            persistent_intermenstrual_records.append((day,))
        elif rtype == 'HKCategoryTypeIdentifierProlongedMenstrualPeriods':
            prolonged_menstrual_records.append((day,))

        elif rtype == 'HKDataTypeSleepDurationGoal' and value:
            sleep_duration_goal = value

        record_count += 1
        if record_count % 500000 == 0:
            print(f"  Processed {record_count:,} records...")

    elif elem.tag == 'WorkoutStatistics':
        # Accumulate stats before parent Workout's end event clears them
        stat_type = elem.get('type', '')
        stat_sum = elem.get('sum')
        if stat_type and stat_sum:
            _pending_workout_stats[stat_type] = float(stat_sum)
        # Don't clear — parent Workout needs the tree structure
        continue

    elif elem.tag == 'Workout':
        distance = 0.0
        calories = 0.0
        # Read from accumulated WorkoutStatistics
        distance = _pending_workout_stats.get('HKQuantityTypeIdentifierDistanceWalkingRunning',
                   _pending_workout_stats.get('HKQuantityTypeIdentifierDistanceCycling', 0.0))
        calories = _pending_workout_stats.get('HKQuantityTypeIdentifierActiveEnergyBurned', 0.0)
        # Fallback to Workout-level attributes (some older exports have them)
        if distance == 0 and elem.get('totalDistance'):
            distance = float(elem.get('totalDistance'))
        if calories == 0 and elem.get('totalEnergyBurned'):
            calories = float(elem.get('totalEnergyBurned'))

        w = {
            'type': elem.get('workoutActivityType', ''),
            'duration_min': float(elem.get('duration', 0)),
            'distance_km': distance,
            'calories': calories,
            'date': parse_date(elem.get('startDate', '')),
        }
        if w['date']:
            workout_records.append(w)
        _pending_workout_stats.clear()

    elif elem.tag == 'VisionPrescription':
        if _pending_vision:
            vp_dt = parse_date(_pending_vision['date'])
            if vp_dt:
                def _rad_to_deg(rad_str):
                    try:
                        return round(math.degrees(float(rad_str)), 1)
                    except (ValueError, TypeError):
                        return None
                right = _pending_vision['right']
                left = _pending_vision['left']
                vision_prescriptions.append({
                    'type': _pending_vision['type'],
                    'date': date_to_day(vp_dt),
                    'right_sphere': right.get('sphere'),
                    'right_cylinder': right.get('cylinder'),
                    'right_axis': _rad_to_deg(right.get('axis')),
                    'left_sphere': left.get('sphere'),
                    'left_cylinder': left.get('cylinder'),
                    'left_axis': _rad_to_deg(left.get('axis')),
                })
            _pending_vision = None

    elif elem.tag == 'WorkoutEvent':
        we_type = elem.get('type', '').replace('HKWorkoutEventType', '')
        if we_type:
            workout_event_counts[we_type] += 1

    elif elem.tag == 'ActivitySummary':
        a = elem.attrib
        try:
            activity_summaries.append({
                'date': a.get('dateComponents', ''),
                'cal': float(a.get('activeEnergyBurned', 0)),
                'cal_goal': float(a.get('activeEnergyBurnedGoal', 0)),
                'exercise': float(a.get('appleExerciseTime', 0)),
                'exercise_goal': float(a.get('appleExerciseTimeGoal', 30)),
                'stand': float(a.get('appleStandHours', 0)),
                'stand_goal': float(a.get('appleStandHoursGoal', 12)),
            })
        except (ValueError, TypeError):
            pass

    elem.clear()

print(f"  Done! Total records processed: {record_count:,}")

# Check ECG — scan directory for all files and use the most recent
import glob as _glob
ecg_dir = os.path.join(os.path.dirname(__file__), 'electrocardiograms')
ecg_files = sorted(_glob.glob(os.path.join(ecg_dir, 'ecg_*.csv')))
ecg_path = ecg_files[-1] if ecg_files else None
if ecg_path:
    with open(ecg_path, 'r') as f:
        lines = f.readlines()
    ecg_date = lines[2].split(',')[1].strip().strip('"').split(' ')[0] if len(lines) > 2 else os.path.basename(ecg_path)[4:14]
    ecg_data = {
        'date': ecg_date,
        'classification': lines[3].split(',')[1].strip().strip('"') if len(lines) > 3 else '未知',
        'device': lines[6].split(',')[1].strip().strip('"') if len(lines) > 6 else '未知',
        'sample_rate': lines[7].split(',')[1].strip().strip('"') if len(lines) > 7 else '未知',
    }
    # Extract voltage samples (µV) — data starts after header (line 13+)
    ecg_samples = []
    for line in lines[13:]:
        line = line.strip()
        if line:
            try:
                ecg_samples.append(float(line))
            except ValueError:
                pass
    # Pick a 5-second window from the middle (512 Hz × 5s = 2560 samples)
    sample_rate = 512
    window_size = sample_rate * 5
    mid = len(ecg_samples) // 2
    start = max(0, mid - window_size // 2)
    end = start + window_size
    if end > len(ecg_samples):
        end = len(ecg_samples)
        start = max(0, end - window_size)
    ecg_window = ecg_samples[start:end]
    # Convert µV to mV for clinical display
    ecg_window_mv = [round(v / 1000, 4) for v in ecg_window]

# ─────────────────────────────────────────────
# Phase 2: Analyze and compute derived metrics
# ─────────────────────────────────────────────

print("Phase 2: Analyzing data...")

# --- Determine adaptive granularity ---
all_day_keys = set()
for d in [monthly_hr, monthly_resting_hr, daily_steps, monthly_spo2]:
    all_day_keys.update(d.keys())
if all_day_keys:
    sorted_days = sorted(all_day_keys)
    first_day = datetime.strptime(sorted_days[0][:10], '%Y-%m-%d')
    last_day = datetime.strptime(sorted_days[-1][:10], '%Y-%m-%d')
    span_days = (last_day - first_day).days
else:
    span_days = 0

gran_labels = {'day': '日', 'week': '週', 'month': '月', 'quarter': '季'}

if args.granularity != 'auto':
    GRANULARITY = args.granularity
    print(f"  Data spans {span_days} days, user selected: {GRANULARITY} ({gran_labels[GRANULARITY]})")
else:
    if span_days <= 60:
        GRANULARITY = 'day'
    elif span_days <= 180:
        GRANULARITY = 'week'
    elif span_days <= 365 * 15:
        GRANULARITY = 'month'
    else:
        GRANULARITY = 'quarter'
    print(f"  Data spans {span_days} days -> auto-selected: {GRANULARITY} ({gran_labels[GRANULARITY]})")

gran_label = gran_labels[GRANULARITY]

# --- Preserve daily-keyed originals for multi-granularity ---
_raw_lists = {
    'hr': dict(monthly_hr), 'resting_hr': dict(monthly_resting_hr),
    'hrv': dict(monthly_hrv), 'spo2': dict(monthly_spo2),
    'resp_rate': dict(monthly_resp_rate), 'walking_speed': dict(monthly_walking_speed),
    'step_length': dict(monthly_step_length), 'double_support': dict(monthly_double_support),
    'audio_exposure': dict(monthly_audio_exposure), 'headphone_exposure': dict(monthly_headphone_exposure),
    'running_power': dict(monthly_running_power), 'running_speed': dict(monthly_running_speed),
    'running_stride': dict(monthly_running_stride), 'running_oscillation': dict(monthly_running_oscillation),
    'running_ground_contact': dict(monthly_running_ground_contact),
    'walking_asymmetry': dict(monthly_walking_asymmetry),
    'stair_ascent': dict(monthly_stair_ascent_speed), 'stair_descent': dict(monthly_stair_descent_speed),
    'walking_hr_avg': dict(monthly_walking_hr_avg), 'cycling_dist': dict(monthly_cycling_distance),
    'physical_effort': dict(monthly_physical_effort),
    'wrist_temp': dict(wrist_temp), 'breath_dist': dict(sleep_breathing_dist),
    'sound_reduction': dict(monthly_sound_reduction),
    # New metrics
    'afib_burden': dict(monthly_afib_burden),
    'cycling_speed': dict(monthly_cycling_speed), 'cycling_power': dict(monthly_cycling_power),
    'cycling_cadence': dict(monthly_cycling_cadence),
    'perfusion_index': dict(monthly_perfusion_index),
    'basal_body_temp': dict(monthly_basal_body_temp),
    'fev1': dict(monthly_fev1), 'fvc': dict(monthly_fvc), 'pef': dict(monthly_pef),
    'eda': dict(monthly_eda),
    'water_temp': dict(monthly_water_temp), 'underwater_depth': dict(monthly_underwater_depth),
    'xc_skiing_speed': dict(monthly_xc_skiing_speed),
    'sleeping_resp_rate': dict(monthly_sleeping_resp_rate),
    'paddle_speed': dict(monthly_paddle_speed), 'rowing_speed': dict(monthly_rowing_speed),
    'workout_effort_score': dict(monthly_workout_effort_score),
}
_raw_scalars = {
    'steps': dict(daily_steps), 'exercise': dict(daily_exercise_min),
    'flights': dict(daily_flights), 'daylight': dict(daily_daylight),
    'basal_energy': dict(daily_basal_energy), 'distance': dict(daily_distance),
    'active_energy': dict(daily_active_energy), 'stand_time': dict(daily_stand_time),
    # New metrics
    'swimming_distance': dict(daily_swimming_distance),
    'swimming_strokes': dict(daily_swimming_strokes),
    'move_time': dict(daily_move_time),
    'dietary_energy': dict(daily_dietary_energy), 'dietary_water': dict(daily_dietary_water),
    'dietary_protein': dict(daily_dietary_protein), 'dietary_carbs': dict(daily_dietary_carbs),
    'dietary_fat': dict(daily_dietary_fat), 'dietary_sugar': dict(daily_dietary_sugar),
    'dietary_fiber': dict(daily_dietary_fiber), 'dietary_sodium': dict(daily_dietary_sodium),
    'dietary_caffeine': dict(daily_dietary_caffeine), 'dietary_cholesterol': dict(daily_dietary_cholesterol),
    'dietary_vitamin_a': dict(daily_dietary_vitamin_a), 'dietary_vitamin_b6': dict(daily_dietary_vitamin_b6),
    'dietary_vitamin_b12': dict(daily_dietary_vitamin_b12), 'dietary_vitamin_c': dict(daily_dietary_vitamin_c),
    'dietary_vitamin_d': dict(daily_dietary_vitamin_d), 'dietary_vitamin_e': dict(daily_dietary_vitamin_e),
    'dietary_vitamin_k': dict(daily_dietary_vitamin_k), 'dietary_folate': dict(daily_dietary_folate),
    'dietary_calcium': dict(daily_dietary_calcium), 'dietary_iron': dict(daily_dietary_iron),
    'dietary_potassium': dict(daily_dietary_potassium), 'dietary_magnesium': dict(daily_dietary_magnesium),
    'dietary_zinc': dict(daily_dietary_zinc), 'dietary_selenium': dict(daily_dietary_selenium),
    'uv_exposure': dict(daily_uv_exposure),
    'snow_sports_distance': dict(daily_snow_sports_distance),
    'xc_skiing_distance': dict(daily_xc_skiing_distance),
    'paddle_distance': dict(daily_paddle_distance), 'rowing_distance': dict(daily_rowing_distance),
    'skating_distance': dict(daily_skating_distance), 'wheelchair_distance': dict(daily_wheelchair_distance),
    'push_count': dict(daily_push_count), 'nike_fuel': dict(daily_nike_fuel),
    'alcoholic_beverages': dict(daily_alcoholic_beverages),
    'dietary_biotin': dict(daily_dietary_biotin), 'dietary_chloride': dict(daily_dietary_chloride),
    'dietary_chromium': dict(daily_dietary_chromium), 'dietary_copper': dict(daily_dietary_copper),
    'dietary_fat_mono': dict(daily_dietary_fat_mono), 'dietary_fat_poly': dict(daily_dietary_fat_poly),
    'dietary_fat_sat': dict(daily_dietary_fat_sat), 'dietary_iodine': dict(daily_dietary_iodine),
    'dietary_manganese': dict(daily_dietary_manganese), 'dietary_molybdenum': dict(daily_dietary_molybdenum),
    'dietary_niacin': dict(daily_dietary_niacin), 'dietary_pantothenic': dict(daily_dietary_pantothenic),
    'dietary_phosphorus': dict(daily_dietary_phosphorus), 'dietary_riboflavin': dict(daily_dietary_riboflavin),
    'dietary_thiamin': dict(daily_dietary_thiamin),
}
_raw_mindful = dict(mindful_sessions)
_raw_handwash = dict(handwashing_count)
_raw_audio_events = dict(audio_exposure_events)
_raw_toothbrush = dict(toothbrushing_count)
_raw_inhaler = dict(inhaler_usage_count)
_raw_env_audio_events = dict(environmental_audio_exposure_events)
_raw_hp_audio_events = dict(headphone_audio_exposure_events)

# --- Rebucket all daily-keyed dicts into chosen granularity ---
monthly_hr = rebucket(monthly_hr, GRANULARITY)
monthly_resting_hr = rebucket(monthly_resting_hr, GRANULARITY)
monthly_hrv = rebucket(monthly_hrv, GRANULARITY)
monthly_spo2 = rebucket(monthly_spo2, GRANULARITY)
monthly_resp_rate = rebucket(monthly_resp_rate, GRANULARITY)
monthly_walking_speed = rebucket(monthly_walking_speed, GRANULARITY)
monthly_step_length = rebucket(monthly_step_length, GRANULARITY)
monthly_double_support = rebucket(monthly_double_support, GRANULARITY)
monthly_audio_exposure = rebucket(monthly_audio_exposure, GRANULARITY)
monthly_headphone_exposure = rebucket(monthly_headphone_exposure, GRANULARITY)
monthly_running_power = rebucket(monthly_running_power, GRANULARITY)
monthly_running_speed = rebucket(monthly_running_speed, GRANULARITY)
monthly_running_stride = rebucket(monthly_running_stride, GRANULARITY)
monthly_running_oscillation = rebucket(monthly_running_oscillation, GRANULARITY)
monthly_running_ground_contact = rebucket(monthly_running_ground_contact, GRANULARITY)
monthly_walking_asymmetry = rebucket(monthly_walking_asymmetry, GRANULARITY)
monthly_stair_ascent_speed = rebucket(monthly_stair_ascent_speed, GRANULARITY)
monthly_stair_descent_speed = rebucket(monthly_stair_descent_speed, GRANULARITY)
monthly_walking_hr_avg = rebucket(monthly_walking_hr_avg, GRANULARITY)
monthly_cycling_distance = rebucket(monthly_cycling_distance, GRANULARITY)
monthly_physical_effort = rebucket(monthly_physical_effort, GRANULARITY)
wrist_temp = rebucket(wrist_temp, GRANULARITY)
sleep_breathing_dist = rebucket(sleep_breathing_dist, GRANULARITY)
monthly_sound_reduction = rebucket(monthly_sound_reduction, GRANULARITY)
# New list-keyed rebuckets
monthly_afib_burden = rebucket(monthly_afib_burden, GRANULARITY)
monthly_cycling_speed = rebucket(monthly_cycling_speed, GRANULARITY)
monthly_cycling_power = rebucket(monthly_cycling_power, GRANULARITY)
monthly_cycling_cadence = rebucket(monthly_cycling_cadence, GRANULARITY)
monthly_perfusion_index = rebucket(monthly_perfusion_index, GRANULARITY)
monthly_basal_body_temp = rebucket(monthly_basal_body_temp, GRANULARITY)
monthly_fev1 = rebucket(monthly_fev1, GRANULARITY)
monthly_fvc = rebucket(monthly_fvc, GRANULARITY)
monthly_pef = rebucket(monthly_pef, GRANULARITY)
monthly_eda = rebucket(monthly_eda, GRANULARITY)
monthly_water_temp = rebucket(monthly_water_temp, GRANULARITY)
monthly_underwater_depth = rebucket(monthly_underwater_depth, GRANULARITY)
monthly_xc_skiing_speed = rebucket(monthly_xc_skiing_speed, GRANULARITY)
monthly_sleeping_resp_rate = rebucket(monthly_sleeping_resp_rate, GRANULARITY)
monthly_paddle_speed = rebucket(monthly_paddle_speed, GRANULARITY)
monthly_rowing_speed = rebucket(monthly_rowing_speed, GRANULARITY)
monthly_workout_effort_score = rebucket(monthly_workout_effort_score, GRANULARITY)
# Scalar/counter rebuckets
mindful_sessions = {k: sum(v) for k, v in rebucket_scalar(mindful_sessions, GRANULARITY).items()}
handwashing_count = {k: sum(v) for k, v in rebucket_scalar(handwashing_count, GRANULARITY).items()}
audio_exposure_events = {k: sum(v) for k, v in rebucket_scalar(audio_exposure_events, GRANULARITY).items()}
toothbrushing_count = {k: sum(v) for k, v in rebucket_scalar(toothbrushing_count, GRANULARITY).items()}
inhaler_usage_count = {k: sum(v) for k, v in rebucket_scalar(inhaler_usage_count, GRANULARITY).items()}
# New scalar rebuckets
monthly_swimming_distance = rebucket_scalar(daily_swimming_distance, GRANULARITY)
monthly_swimming_strokes = rebucket_scalar(daily_swimming_strokes, GRANULARITY)
monthly_move_time = rebucket_scalar(daily_move_time, GRANULARITY)
monthly_dietary_energy = rebucket_scalar(daily_dietary_energy, GRANULARITY)
monthly_dietary_water = rebucket_scalar(daily_dietary_water, GRANULARITY)
monthly_uv_exposure = rebucket_scalar(daily_uv_exposure, GRANULARITY)
monthly_snow_sports_distance = rebucket_scalar(daily_snow_sports_distance, GRANULARITY)

# --- Sleep Analysis ---
# Group sleep records by night
nights = defaultdict(lambda: {'in_bed': 0, 'asleep': 0, 'core': 0, 'deep': 0, 'rem': 0, 'awake': 0})
for start_dt, end_dt, val in sleep_records:
    night = sleep_night(start_dt)
    duration_hrs = (end_dt - start_dt).total_seconds() / 3600
    if duration_hrs < 0 or duration_hrs > 24:
        continue

    if 'InBed' in val:
        nights[night]['in_bed'] += duration_hrs
    elif 'AsleepCore' in val:
        nights[night]['core'] += duration_hrs
        nights[night]['asleep'] += duration_hrs
    elif 'AsleepDeep' in val:
        nights[night]['deep'] += duration_hrs
        nights[night]['asleep'] += duration_hrs
    elif 'AsleepREM' in val:
        nights[night]['rem'] += duration_hrs
        nights[night]['asleep'] += duration_hrs
    elif 'AsleepUnspecified' in val:
        nights[night]['asleep'] += duration_hrs
    elif 'Awake' in val:
        nights[night]['awake'] += duration_hrs

# Filter out unreasonable nights (less than 1h or more than 18h)
valid_nights = {k: v for k, v in nights.items()
                if 1 < max(v['in_bed'], v['asleep']) < 18}

def day_str_to_bucket(day_str):
    """Convert a YYYY-MM-DD string to the current GRANULARITY bucket."""
    dt = datetime.strptime(day_str[:10], '%Y-%m-%d')
    if GRANULARITY == 'day':
        return day_str[:10]
    elif GRANULARITY == 'week':
        return date_to_week(dt)
    elif GRANULARITY == 'quarter':
        return date_to_quarter(dt)
    else:
        return day_str[:7]

# Sleep averages (using adaptive granularity)
monthly_sleep = defaultdict(lambda: {'total': [], 'core': [], 'deep': [], 'rem': [], 'awake': []})
for night_date, data in valid_nights.items():
    month = day_str_to_bucket(night_date)
    total = data['asleep'] if data['asleep'] > 0 else data['in_bed']
    if total > 0:
        monthly_sleep[month]['total'].append(total)
    if data['core'] > 0:
        monthly_sleep[month]['core'].append(data['core'])
    if data['deep'] > 0:
        monthly_sleep[month]['deep'].append(data['deep'])
    if data['rem'] > 0:
        monthly_sleep[month]['rem'].append(data['rem'])
    if data['awake'] > 0:
        monthly_sleep[month]['awake'].append(data['awake'])

# Build daily sleep totals for multi-granularity support
_raw_sleep_total = {}
for night_date, data in valid_nights.items():
    total = data['asleep'] if data['asleep'] > 0 else data['in_bed']
    if total > 0:
        _raw_sleep_total[night_date] = total

# --- Daily Aggregations (using adaptive granularity) ---
monthly_steps = rebucket_scalar(daily_steps, GRANULARITY)
monthly_distance = rebucket_scalar(daily_distance, GRANULARITY)
monthly_flights_agg = rebucket_scalar(daily_flights, GRANULARITY)
monthly_exercise = rebucket_scalar(daily_exercise_min, GRANULARITY)
monthly_daylight = rebucket_scalar(daily_daylight, GRANULARITY)
monthly_basal_energy = rebucket_scalar(daily_basal_energy, GRANULARITY)
monthly_active_energy = rebucket_scalar(daily_active_energy, GRANULARITY)
monthly_stand_time = rebucket_scalar(daily_stand_time, GRANULARITY)

# --- Activity Ring Completion ---
ring_data = {'move': 0, 'exercise': 0, 'stand': 0, 'total': 0}
monthly_ring = defaultdict(lambda: {'move': 0, 'exercise': 0, 'stand': 0, 'total': 0})
for a in activity_summaries:
    if a['cal_goal'] > 0 and a['exercise_goal'] > 0 and a['stand_goal'] > 0:
        ring_data['total'] += 1
        month = day_str_to_bucket(a['date'])
        monthly_ring[month]['total'] += 1
        if a['cal'] >= a['cal_goal']:
            ring_data['move'] += 1
            monthly_ring[month]['move'] += 1
        if a['exercise'] >= a['exercise_goal']:
            ring_data['exercise'] += 1
            monthly_ring[month]['exercise'] += 1
        if a['stand'] >= a['stand_goal']:
            ring_data['stand'] += 1
            monthly_ring[month]['stand'] += 1

# --- Workout analysis ---
workout_types = Counter()
workout_monthly = defaultdict(int)
workout_by_type = defaultdict(lambda: {'count': 0, 'total_duration': 0, 'total_distance': 0, 'total_calories': 0})
for w in workout_records:
    wtype = w['type'].replace('HKWorkoutActivityType', '')
    workout_types[wtype] += 1
    workout_monthly[day_str_to_bucket(date_to_day(w['date']))] += 1
    workout_by_type[wtype]['count'] += 1
    workout_by_type[wtype]['total_duration'] += w['duration_min']
    workout_by_type[wtype]['total_distance'] += w['distance_km']
    workout_by_type[wtype]['total_calories'] += w['calories']

# --- Compute latest and overall stats ---
def safe_mean(lst):
    return statistics.mean(lst) if lst else 0

def safe_median(lst):
    return statistics.median(lst) if lst else 0

def trend_direction(data_dict, recent_months=6):
    """Check if a metric is trending up, down, or stable over recent months."""
    sorted_months = sorted(data_dict.keys())
    if len(sorted_months) < 3:
        return 'stable', 0
    recent = sorted_months[-recent_months:] if len(sorted_months) >= recent_months else sorted_months
    values = [safe_mean(data_dict[m]) for m in recent if data_dict[m]]
    if len(values) < 3:
        return 'stable', 0
    first_half = safe_mean(values[:len(values)//2])
    second_half = safe_mean(values[len(values)//2:])
    if first_half == 0:
        return 'stable', 0
    pct_change = ((second_half - first_half) / first_half) * 100
    if pct_change > 5:
        return 'up', pct_change
    elif pct_change < -5:
        return 'down', pct_change
    return 'stable', pct_change

# Latest body mass
latest_weight = body_mass_timeline[-1][1] if body_mass_timeline else None
latest_height = height_records[-1][1] if height_records else None
bmi = None
if latest_weight and latest_height:
    bmi = latest_weight / ((latest_height / 100) ** 2)

# Latest VO2 Max
latest_vo2 = vo2max_timeline[-1][1] if vo2max_timeline else None

# All months sorted
all_months = sorted(set(
    list(monthly_hr.keys()) + list(monthly_steps.keys()) +
    list(monthly_resting_hr.keys()) + list(monthly_spo2.keys())
))

# Recent 12 months for summary stats
recent_12 = all_months[-12:] if len(all_months) >= 12 else all_months

# Overall averages for recent period
recent_resting_hr_values = []
for m in recent_12:
    recent_resting_hr_values.extend(monthly_resting_hr.get(m, []))

recent_hrv_values = []
for m in recent_12:
    recent_hrv_values.extend(monthly_hrv.get(m, []))

recent_spo2_values = []
for m in recent_12:
    recent_spo2_values.extend(monthly_spo2.get(m, []))

recent_step_daily = []
for m in recent_12:
    recent_step_daily.extend(monthly_steps.get(m, []))

recent_sleep_total = []
for m in recent_12:
    recent_sleep_total.extend(monthly_sleep.get(m, {}).get('total', []))

# Date range
data_start = all_months[0] if all_months else 'N/A'
data_end = all_months[-1] if all_months else 'N/A'
data_start_precise = sorted_days[0] if all_day_keys else 'N/A'
data_end_precise = sorted_days[-1] if all_day_keys else 'N/A'

print("Phase 3: Generating HTML report...")

# ─────────────────────────────────────────────
# Phase 3: Generate HTML Report
# ─────────────────────────────────────────────

def fmt_months_labels(months):
    return json.dumps(months)

def fmt_values(months, data_dict, agg='mean'):
    vals = []
    for m in months:
        if m in data_dict and data_dict[m]:
            if agg == 'mean':
                vals.append(round(safe_mean(data_dict[m]), 1))
            elif agg == 'median':
                vals.append(round(safe_median(data_dict[m]), 1))
            elif agg == 'sum':
                vals.append(round(sum(data_dict[m]), 1))
        else:
            vals.append(None)
    return json.dumps(vals)

def fmt_daily_avg(months, data_dict):
    vals = []
    for m in months:
        if m in data_dict and data_dict[m]:
            vals.append(round(safe_mean(data_dict[m]), 0))
        else:
            vals.append(None)
    return json.dumps(vals)

def fmt_timeline(timeline):
    labels = json.dumps([t[0] for t in timeline])
    values = json.dumps([round(t[1], 1) for t in timeline])
    return labels, values

# --- Build multi-granularity chart data for in-browser switching ---
GRANS = ['day', 'week', 'month', 'quarter']

def _series_list(raw_daily_dict, gran, agg='mean'):
    """Rebucket a daily-keyed list dict and return {labels, values}."""
    bucketed = rebucket(raw_daily_dict, gran)
    keys = sorted(bucketed.keys())
    if agg == 'mean':
        vals = [round(safe_mean(bucketed[k]), 1) if bucketed[k] else None for k in keys]
    else:
        vals = [round(sum(bucketed[k]), 1) if bucketed[k] else None for k in keys]
    return [keys, vals]

def _series_scalar(raw_daily_dict, gran, agg='mean'):
    """Rebucket a daily-keyed scalar dict and return [labels, values]."""
    bucketed = rebucket_scalar(raw_daily_dict, gran)
    keys = sorted(bucketed.keys())
    if agg == 'mean':
        vals = [round(safe_mean(bucketed[k]), 0) for k in keys]
    else:
        vals = [round(sum(bucketed[k]), 0) for k in keys]
    return [keys, vals]

# Compute chart data for ALL granularities using preserved daily originals
multi_gran = {}
for g in GRANS:
    d = {}
    # List-valued metrics (mean aggregation)
    for name, raw in _raw_lists.items():
        d[name] = _series_list(raw, g)
    # Scalar-valued metrics (mean = daily average)
    for name, raw in _raw_scalars.items():
        d[name] = _series_scalar(raw, g)
    # Mindful and handwash (sum aggregation)
    d['mindful'] = _series_scalar(_raw_mindful, g, agg='sum')
    d['handwash'] = _series_scalar(_raw_handwash, g, agg='sum')
    d['audio_events'] = _series_scalar(_raw_audio_events, g, agg='sum')
    d['toothbrush'] = _series_scalar(_raw_toothbrush, g, agg='sum')
    d['inhaler'] = _series_scalar(_raw_inhaler, g, agg='sum')
    d['env_audio_events'] = _series_scalar(_raw_env_audio_events, g, agg='sum')
    d['hp_audio_events'] = _series_scalar(_raw_hp_audio_events, g, agg='sum')
    # Sleep duration
    d['sleep_total'] = _series_scalar(_raw_sleep_total, g)
    # HR overview (need min/max too)
    hr_b = rebucket(_raw_lists['hr'], g)
    hr_keys = sorted(hr_b.keys())
    d['hr_min'] = [hr_keys, [round(min(hr_b[k]), 1) if hr_b.get(k) else None for k in hr_keys]]
    d['hr_max'] = [hr_keys, [round(max(hr_b[k]), 1) if hr_b.get(k) else None for k in hr_keys]]
    # Cycling distance (sum per period)
    cd_b = rebucket(_raw_lists['cycling_dist'], g)
    cd_keys = sorted(cd_b.keys())
    d['cycling_dist_sum'] = [cd_keys, [round(sum(cd_b[k]), 1) if cd_b.get(k) else None for k in cd_keys]]
    multi_gran[g] = d

multi_gran_json = json.dumps(multi_gran, ensure_ascii=False)

# Ring completion rates
ring_move_pct = round(ring_data['move'] / ring_data['total'] * 100, 1) if ring_data['total'] > 0 else 0
ring_exercise_pct = round(ring_data['exercise'] / ring_data['total'] * 100, 1) if ring_data['total'] > 0 else 0
ring_stand_pct = round(ring_data['stand'] / ring_data['total'] * 100, 1) if ring_data['total'] > 0 else 0

# Workout type translation
wtype_zh = {
    'Walking': '步行',
    'Running': '跑步',
    'Cycling': '自行車',
    'Hiking': '健行',
    'Rowing': '划船',
    'Swimming': '游泳',
    'Yoga': '瑜珈',
    'FunctionalStrengthTraining': '功能性肌力訓練',
    'TraditionalStrengthTraining': '重量訓練',
    'Elliptical': '橢圓機',
    'CoreTraining': '核心訓練',
}

# Workout event type translation
wevent_zh = {
    'Segment': '分段',
    'Pause': '暫停',
    'Resume': '恢復',
    'MotionPaused': '自動暫停',
    'MotionResumed': '自動恢復',
    'Lap': '圈數',
    'Marker': '標記',
}

# Status badges
def health_badge(value, good_range, warn_range, unit='', inverse=False, dp=1):
    """Generate a color-coded status. Uses rounded value to match display."""
    if value is None:
        return '無資料', '#999', ''
    # Round to the same precision as displayed, so badge matches what user sees
    value = round(value, dp)
    if inverse:
        if value <= good_range[1]:
            return '正常', '#2ecc71', ''
        elif value <= warn_range[1]:
            return '注意', '#f39c12', ''
        else:
            return '偏高', '#e74c3c', ''
    else:
        if good_range[0] <= value <= good_range[1]:
            return '正常', '#2ecc71', ''
        elif warn_range[0] <= value <= warn_range[1]:
            return '注意', '#f39c12', ''
        else:
            return '異常', '#e74c3c', ''

def badge_with_note(value, good_range, warn_range, good_note, warn_note, bad_note, dp=1):
    """Health badge with an explanation note."""
    if value is None:
        return '無資料', '#999', ''
    value = round(value, dp)
    if good_range[0] <= value <= good_range[1]:
        return '正常', '#2ecc71', good_note
    elif warn_range[0] <= value <= warn_range[1]:
        return '注意', '#f39c12', warn_note
    else:
        return '異常', '#e74c3c', bad_note

# Compute health assessments
rhr_avg = safe_mean(recent_resting_hr_values) if recent_resting_hr_values else None
rhr_status, rhr_color, rhr_note = badge_with_note(
    rhr_avg, (50, 100), (40, 110),
    '在正常範圍內（本報告採用 50-100 bpm；AHA 一般標準 60-100 bpm，規律運動者可低至 50 bpm 以上仍屬正常）',
    f'略偏離一般正常範圍，若無規律運動習慣建議留意',
    f'明顯偏離正常範圍，建議就醫評估')

hrv_avg = safe_mean(recent_hrv_values) if recent_hrv_values else None

spo2_avg = safe_mean(recent_spo2_values) if recent_spo2_values else None
spo2_status, spo2_color, spo2_note = badge_with_note(
    spo2_avg, (95, 100), (90, 100),
    '在正常範圍 95-100% 內',
    '略低於正常值 95%，建議留意',
    '明顯偏低，建議就醫檢查')

steps_avg = safe_mean(recent_step_daily) if recent_step_daily else None
steps_status, steps_color, steps_note = badge_with_note(
    steps_avg, (7500, 100000), (5000, 100000),
    '達到每日建議量 7,500 步以上',
    '略低於建議量，建議增加日常活動',
    '遠低於建議量，建議增加日常活動')

sleep_avg = safe_mean(recent_sleep_total) if recent_sleep_total else None
sleep_status, sleep_color, sleep_note = badge_with_note(
    sleep_avg, (7, 9), (6, 10),
    '符合建議的 7-9 小時',
    f'略偏離建議的 7-9 小時（目標 {sleep_duration_goal}hr）',
    '明顯偏離建議的 7-9 小時，請留意睡眠品質')

def bmi_classify(val):
    """Classify BMI with distinct handling for underweight vs overweight."""
    if val is None:
        return '無資料', '#999', ''
    val = round(val, 1)
    if 18.5 <= val < 24:
        return '正常', '#2ecc71', '在正常範圍內（衛福部標準 18.5 ≤ BMI < 24；WHO 全球標準 18.5-24.9）'
    elif val < 16:
        return '異常', '#e74c3c', f'BMI {val} 屬於重度過輕（<16），建議就醫評估營養狀態'
    elif val < 18.5:
        return '注意', '#f39c12', f'BMI {val} 屬於過輕（<18.5），建議留意營養攝取'
    elif val < 27:
        return '注意', '#f39c12', f'BMI {val} 屬於過重範圍（衛福部標準 24 ≤ BMI < 27），建議留意體重管理'
    else:
        return '異常', '#e74c3c', f'BMI {val} 屬於肥胖（衛福部標準 BMI ≥ 27），建議就醫諮詢'
bmi_status, bmi_color, bmi_note = bmi_classify(bmi)

bp_sys = bp_records['systolic'][-1][1] if bp_records['systolic'] else None
bp_dia = bp_records['diastolic'][-1][1] if bp_records['diastolic'] else None

def bp_classify(sys_val, dia_val):
    """Classify BP per 2025 AHA/ACC guidelines (Circulation 2025; thresholds unchanged from 2017), evaluating both SBP and DBP."""
    if sys_val is None:
        return '無資料', '#999', ''
    s, d = round(sys_val), round(dia_val) if dia_val else 0
    # Classify SBP and DBP independently, take the worst
    if s >= 140 or d >= 90:
        return '第二期高血壓', '#e74c3c', f'{s}/{d} mmHg 屬於第二期高血壓（≥140/90），建議儘速就醫'
    if s >= 130 or d >= 80:
        return '第一期高血壓', '#e74c3c', f'{s}/{d} mmHg 屬於第一期高血壓（130-139/80-89），建議生活方式調整並定期追蹤'
    if s >= 120 and d < 80:
        return '血壓偏高', '#f39c12', f'收縮壓 {s} 屬於血壓偏高（120-129/<80），建議留意飲食與運動'
    return '正常', '#2ecc71', '血壓在正常範圍內（<120/<80）'

bp_status, bp_color, bp_note = bp_classify(bp_sys, bp_dia)

def vo2_classify(val, dob, sex):
    """Classify VO2 Max using age/sex-adjusted ACSM reference percentiles."""
    if val is None:
        return '無資料', '#999', ''
    # ACSM reference: (age_min, age_max): (poor_upper, fair_upper, good_upper)
    male_table = {
        (0, 29): (33, 40, 48), (30, 39): (31, 38, 45), (40, 49): (28, 35, 42),
        (50, 59): (25, 32, 39), (60, 69): (22, 28, 35), (70, 99): (19, 25, 32),
    }
    female_table = {
        (0, 29): (27, 33, 40), (30, 39): (25, 31, 38), (40, 49): (23, 28, 35),
        (50, 59): (20, 25, 31), (60, 69): (17, 22, 28), (70, 99): (15, 19, 25),
    }
    age = None
    if dob:
        try:
            age = datetime.now().year - int(dob[:4])
        except (ValueError, TypeError):
            pass
    is_female = (sex == '女')
    table = female_table if is_female else male_table
    thresholds = None
    if age is not None:
        for (lo, hi), t in table.items():
            if lo <= age <= hi:
                thresholds = t
                break
    if thresholds is None:
        # Fallback to generic thresholds
        thresholds = (25, 33, 40) if is_female else (30, 38, 46)
    poor_upper, fair_upper, good_upper = thresholds
    sex_label = '女性' if is_female else '男性'
    age_label = f'{age} 歲' if age else '年齡未知'
    ref = f'（參考：{sex_label} {age_label}，良好 ≥{good_upper}、尚可 {fair_upper}-{good_upper - 1}、偏低 <{fair_upper} mL/min·kg）'
    val = round(val, 1)
    if val >= good_upper:
        return '良好', '#2ecc71', f'心肺適能良好{ref}'
    elif val >= fair_upper:
        return '尚可', '#f39c12', f'心肺適能尚可，建議增加有氧運動{ref}'
    else:
        return '偏低', '#e74c3c', f'心肺適能偏低，建議就醫評估{ref}'
vo2_status, vo2_color, vo2_note = vo2_classify(
    latest_vo2, personal_info.get('dob'), personal_info.get('sex'))

# VO2 Max trend
vo2_labels, vo2_values = fmt_timeline(vo2max_timeline) if vo2max_timeline else ('[]', '[]')

# Body mass trend
bm_labels, bm_values = fmt_timeline(body_mass_timeline) if body_mass_timeline else ('[]', '[]')

# Walking steadiness trend
ws_labels, ws_values = fmt_timeline(walking_steadiness) if walking_steadiness else ('[]', '[]')

# HR Recovery trend
hrr_labels, hrr_values = fmt_timeline(hr_recovery) if hr_recovery else ('[]', '[]')

# 6-min walk
smw_labels, smw_values = fmt_timeline(six_min_walk) if six_min_walk else ('[]', '[]')

# New timeline data
bf_labels, bf_values = fmt_timeline(body_fat_timeline) if body_fat_timeline else ('[]', '[]')
lbm_labels, lbm_values = fmt_timeline(lean_body_mass_timeline) if lean_body_mass_timeline else ('[]', '[]')
bt_labels, bt_values = fmt_timeline(body_temp_records) if body_temp_records else ('[]', '[]')
cftp_labels, cftp_values = fmt_timeline(cycling_ftp_timeline) if cycling_ftp_timeline else ('[]', '[]')
bac_labels, bac_values = fmt_timeline(blood_alcohol_records) if blood_alcohol_records else ('[]', '[]')

# Determine which new data sections have data (for conditional rendering)
has_body_composition = bool(body_fat_timeline or lean_body_mass_timeline)
has_afib = bool(irregular_rhythm_events or monthly_afib_burden)
has_swimming = bool(daily_swimming_distance or daily_swimming_strokes)
has_nutrition = bool(daily_dietary_energy or daily_dietary_water or daily_dietary_protein)
has_cycling_advanced = bool(monthly_cycling_speed or monthly_cycling_power or cycling_ftp_timeline)
has_reproductive = bool(menstrual_flow_records or monthly_basal_body_temp or ovulation_test_records)
has_pulmonary = bool(monthly_fev1 or monthly_fvc or monthly_pef)
has_diving = bool(monthly_water_temp or monthly_underwater_depth)
has_snow_sports = bool(daily_snow_sports_distance or monthly_xc_skiing_speed or daily_xc_skiing_distance)
has_clinical_other = bool(monthly_eda or blood_alcohol_records or inhaler_usage_count or insulin_delivery_records)
has_symptoms = any(symptom_counts.values())
has_other_sports = bool(daily_paddle_distance or daily_rowing_distance or daily_skating_distance)
has_wheelchair = bool(daily_wheelchair_distance or daily_push_count)

# Menstrual flow value translation
menstrual_flow_zh = {
    'HKCategoryValueMenstrualFlowUnspecified': '未指定',
    'HKCategoryValueMenstrualFlowLight': '少量',
    'HKCategoryValueMenstrualFlowMedium': '中量',
    'HKCategoryValueMenstrualFlowHeavy': '大量',
    'HKCategoryValueMenstrualFlowNone': '無',
}
cervical_mucus_zh = {
    'HKCategoryValueCervicalMucusQualityDry': '乾燥',
    'HKCategoryValueCervicalMucusQualitySticky': '黏稠',
    'HKCategoryValueCervicalMucusQualityCreamy': '乳狀',
    'HKCategoryValueCervicalMucusQualityWatery': '水狀',
    'HKCategoryValueCervicalMucusQualityEggWhite': '蛋清狀',
}
ovulation_zh = {
    'HKCategoryValueOvulationTestResultNegative': '陰性',
    'HKCategoryValueOvulationTestResultLuteinizingHormoneSurge': 'LH 高峰',
    'HKCategoryValueOvulationTestResultIndeterminate': '不確定',
    'HKCategoryValueOvulationTestResultEstrogenSurge': '雌激素高峰',
}
pregnancy_test_zh = {
    'HKCategoryValuePregnancyTestResultNegative': '陰性',
    'HKCategoryValuePregnancyTestResultPositive': '陽性',
    'HKCategoryValuePregnancyTestResultIndeterminate': '不確定',
}
progesterone_test_zh = {
    'HKCategoryValueProgesteroneTestResultNegative': '陰性',
    'HKCategoryValueProgesteroneTestResultPositive': '陽性',
    'HKCategoryValueProgesteroneTestResultIndeterminate': '不確定',
}

# Monthly ring completion for chart
ring_months = sorted(monthly_ring.keys())
ring_move_rates = json.dumps([round(monthly_ring[m]['move']/monthly_ring[m]['total']*100, 1) if monthly_ring[m]['total']>0 else 0 for m in ring_months])
ring_exercise_rates = json.dumps([round(monthly_ring[m]['exercise']/monthly_ring[m]['total']*100, 1) if monthly_ring[m]['total']>0 else 0 for m in ring_months])
ring_stand_rates = json.dumps([round(monthly_ring[m]['stand']/monthly_ring[m]['total']*100, 1) if monthly_ring[m]['total']>0 else 0 for m in ring_months])

# Hourly stand rate (0-23)
stand_hour_labels = json.dumps([f'{h}:00' for h in range(24)])
stand_hour_rates = json.dumps([round(stand_hour_by_hour[h] / stand_hour_total[h] * 100, 1) if stand_hour_total[h] > 0 else 0 for h in range(24)])
stand_hour_total_count = sum(stand_hour_total.values())
stand_hour_stood_count = sum(stand_hour_by_hour.values())
stand_hour_pct = round(stand_hour_stood_count / stand_hour_total_count * 100, 1) if stand_hour_total_count > 0 else 0

# Monthly workout counts
wk_months = sorted(workout_monthly.keys())
wk_counts = json.dumps([workout_monthly[m] for m in wk_months])

# Sleep stages for recent data (months with stage data)
sleep_months_with_stages = sorted([m for m in monthly_sleep if monthly_sleep[m]['core']])
sleep_core_vals = json.dumps([round(safe_mean(monthly_sleep[m]['core']), 1) for m in sleep_months_with_stages])
sleep_deep_vals = json.dumps([round(safe_mean(monthly_sleep[m]['deep']), 1) for m in sleep_months_with_stages])
sleep_rem_vals = json.dumps([round(safe_mean(monthly_sleep[m]['rem']), 1) for m in sleep_months_with_stages])
sleep_awake_vals = json.dumps([round(safe_mean(monthly_sleep[m]['awake']), 1) for m in sleep_months_with_stages])

# Total workout stats
total_workout_count = len(workout_records)
total_workout_duration = sum(w['duration_min'] for w in workout_records)
total_workout_distance = sum(w['distance_km'] for w in workout_records)
total_workout_calories = sum(w['calories'] for w in workout_records)

# Number of workout routes
workout_routes_count = len([f for f in os.listdir(os.path.join(os.path.dirname(__file__), 'workout-routes')) if f.endswith('.gpx')])

# Yearly workout breakdown
yearly_workouts = defaultdict(lambda: defaultdict(int))
for w in workout_records:
    year = str(w['date'].year)
    wtype = w['type'].replace('HKWorkoutActivityType', '')
    yearly_workouts[year][wtype] += 1

# Recent 6-month averages for key metrics
recent_6 = all_months[-6:] if len(all_months) >= 6 else all_months

# Trend analysis
rhr_trend, rhr_trend_pct = trend_direction(monthly_resting_hr)
hrv_trend, hrv_trend_pct = trend_direction(monthly_hrv)
steps_trend, steps_trend_pct = trend_direction(monthly_steps)

def trend_arrow(direction):
    if direction == 'up': return '↑'
    elif direction == 'down': return '↓'
    return '→'

def trend_text(direction, pct, positive_is_good=True):
    arrow = trend_arrow(direction)
    abs_pct = abs(round(pct, 1))
    if direction == 'stable':
        return f'{arrow} 穩定'
    word = '上升' if direction == 'up' else '下降'
    return f'{arrow} {word} {abs_pct}%'

# ─────────────────────────────────────────────
# HTML Template
# ─────────────────────────────────────────────

html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>個人健康報告 — {datetime.now().strftime('%Y 年 %m 月 %d 日')}</title>
<script src="chart.min.js"></script>
<style>
  :root {{
    --bg: #f6f8fb;
    --card: #ffffff;
    --primary: #1a73e8;
    --primary-light: #e8f0fe;
    --text: #202124;
    --text-secondary: #5f6368;
    --border: #e0e0e0;
    --green: #2ecc71;
    --yellow: #f39c12;
    --red: #e74c3c;
    --blue: #3498db;
    --purple: #9b59b6;
    --orange: #e67e22;
    --pink: #e91e63;
  }}

  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans TC', 'PingFang TC', 'Microsoft JhengHei', sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.6;
    min-height: 100vh;
    overflow-x: hidden;
  }}

  .header {{
    background: linear-gradient(135deg, #1a73e8 0%, #0d47a1 100%);
    color: white;
    padding: 2.5rem 2rem;
    text-align: center;
  }}
  .header h1 {{
    font-size: 2rem;
    font-weight: 700;
    margin-bottom: 0.5rem;
    letter-spacing: 2px;
  }}
  .header .subtitle {{
    font-size: 1rem;
    opacity: 0.9;
  }}

  .container {{
    max-width: 1200px;
    margin: 0 auto;
    padding: 1.5rem;
    overflow-x: hidden;
  }}

  /* Profile Card */
  .profile-card {{
    background: var(--card);
    border-radius: 12px;
    padding: 1.5rem 2rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    display: flex;
    flex-wrap: wrap;
    gap: 1.5rem;
    align-items: center;
  }}
  .profile-card .info {{ flex: 1; min-width: 200px; }}
  .profile-card .info h2 {{ font-size: 1.2rem; margin-bottom: 0.25rem; }}
  .profile-card .info p {{ color: var(--text-secondary); font-size: 0.9rem; }}
  .profile-card .stats {{
    display: flex;
    gap: 2rem;
    flex-wrap: wrap;
  }}
  .profile-card .stat-item {{
    text-align: center;
  }}
  .profile-card .stat-item .value {{
    font-size: 1.3rem;
    font-weight: 700;
    color: var(--primary);
  }}
  .profile-card .stat-item .label {{
    font-size: 0.75rem;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 1px;
  }}

  /* Summary Grid */
  .summary-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 1rem;
    margin-bottom: 1.5rem;
  }}
  .summary-card {{
    background: var(--card);
    border-radius: 12px;
    padding: 1.25rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border-left: 4px solid var(--primary);
  }}
  .summary-card .card-label {{
    font-size: 0.8rem;
    color: var(--text-secondary);
    margin-bottom: 0.25rem;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }}
  .summary-card .card-value {{
    font-size: 1.6rem;
    font-weight: 700;
    margin-bottom: 0.15rem;
  }}
  .summary-card .card-unit {{
    font-size: 0.85rem;
    color: var(--text-secondary);
    font-weight: 400;
  }}
  .summary-card .card-status {{
    display: inline-block;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 0.75rem;
    font-weight: 600;
    margin-top: 0.3rem;
  }}
  .summary-card .card-trend {{
    font-size: 0.8rem;
    color: var(--text-secondary);
    margin-top: 0.2rem;
  }}
  .summary-card .card-note {{
    font-size: 0.78rem;
    color: var(--text-secondary);
    margin-top: 0.3rem;
    line-height: 1.4;
  }}

  /* Section */
  .section {{
    margin-bottom: 2rem;
  }}
  .section-title {{
    font-size: 1.3rem;
    font-weight: 700;
    color: var(--text);
    margin-bottom: 1rem;
    padding-bottom: 0.5rem;
    border-bottom: 2px solid var(--primary);
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }}
  .section-title .icon {{
    font-size: 1.4rem;
  }}

  /* Chart Card */
  .chart-card {{
    background: var(--card);
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    overflow: hidden;
    min-width: 0;
  }}
  .chart-card h3 {{
    font-size: 1rem;
    margin-bottom: 0.25rem;
    color: var(--text-secondary);
  }}
  .chart-card .chart-desc {{
    font-size: 0.8rem;
    color: #888;
    margin-bottom: 0.75rem;
    line-height: 1.4;
  }}
  .chart-container {{
    position: relative;
    height: 280px;
  }}

  /* ECG clinical grid */
  .ecg-container {{
    position: relative;
    height: 300px;
    background: #fff5f5;
    border-radius: 8px;
    overflow: hidden;
  }}
  @media (prefers-color-scheme: dark) {{
    .ecg-container {{ background: #1a1212; }}
  }}

  /* Data table */
  .data-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
  }}
  .data-table th {{
    text-align: left;
    padding: 0.75rem 1rem;
    border-bottom: 2px solid var(--border);
    color: var(--text-secondary);
    font-weight: 600;
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }}
  .data-table td {{
    padding: 0.6rem 1rem;
    border-bottom: 1px solid var(--border);
  }}
  .data-table tr:last-child td {{ border-bottom: none; }}
  .data-table tr:hover {{ background: var(--primary-light); }}

  /* Two column */
  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1rem;
    min-width: 0;
  }}
  .two-col > * {{
    min-width: 0;
  }}

  /* Metric row */
  .metric-row {{
    display: flex;
    justify-content: space-between;
    padding: 0.6rem 0;
    border-bottom: 1px solid #f0f0f0;
  }}
  .metric-row:last-child {{ border-bottom: none; }}
  .metric-label {{ color: var(--text-secondary); }}
  .metric-value {{ font-weight: 600; }}

  /* Alert box */
  .alert-box {{
    background: #fff3cd;
    border: 1px solid #ffc107;
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: 1rem;
    font-size: 0.9rem;
  }}
  .alert-box.danger {{
    background: #f8d7da;
    border-color: #f5c6cb;
  }}
  .alert-box.info {{
    background: var(--primary-light);
    border-color: var(--primary);
  }}

  /* Footer */
  .footer {{
    text-align: center;
    padding: 2rem;
    color: var(--text-secondary);
    font-size: 0.8rem;
    border-top: 1px solid var(--border);
    margin-top: 2rem;
  }}

  /* Ring progress */
  .ring-container {{
    display: flex;
    gap: 2rem;
    justify-content: center;
    flex-wrap: wrap;
    margin: 1rem 0;
  }}
  .ring-item {{
    text-align: center;
  }}
  .ring-item .ring-pct {{
    font-size: 1.8rem;
    font-weight: 700;
  }}
  .ring-item .ring-label {{
    font-size: 0.85rem;
    color: var(--text-secondary);
  }}

  /* Workout cards */
  .workout-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1rem;
  }}
  .workout-card {{
    background: var(--card);
    border-radius: 10px;
    padding: 1.2rem;
    text-align: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
  }}
  .workout-card .wk-count {{
    font-size: 2rem;
    font-weight: 700;
    color: var(--primary);
  }}
  .workout-card .wk-type {{
    font-size: 0.9rem;
    color: var(--text-secondary);
    margin-bottom: 0.5rem;
  }}
  .workout-card .wk-detail {{
    font-size: 0.8rem;
    color: var(--text-secondary);
  }}

  /* Disclaimer */
  .disclaimer {{
    background: #f0f0f0;
    border-radius: 8px;
    padding: 1rem 1.5rem;
    font-size: 0.8rem;
    color: var(--text-secondary);
    margin-top: 1.5rem;
  }}

  @media print {{
    .header {{ background: #1a73e8 !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .chart-container {{ height: 200px; }}
    body {{ font-size: 10pt; }}
  }}

  @media (max-width: 768px) {{
    .two-col {{ grid-template-columns: 1fr; }}
    .container {{ padding: 1rem; }}
    .header h1 {{ font-size: 1.5rem; }}
  }}
</style>
</head>
<body>

<div class="header">
  <h1>&#9829; 個人健康分析報告</h1>
  <div class="subtitle">資料來源：Apple Health &nbsp;|&nbsp; 匯出日期：{export_date or '未知'} &nbsp;|&nbsp; 報告產生日期：{datetime.now().strftime('%Y 年 %m 月 %d 日')}</div>
</div>

<div class="container">

<!-- ===== Profile ===== -->
<div class="profile-card">
  <div class="info">
    <h2>個人資料</h2>
    <p>出生日期：{personal_info['dob'] or '未知'}（{(datetime.now().year - int(personal_info['dob'][:4])) if personal_info['dob'] else '?'} 歲） &nbsp;|&nbsp; 性別：{personal_info['sex']} &nbsp;|&nbsp; 血型：{personal_info['blood_type']}{' &nbsp;|&nbsp; 膚質：' + personal_info['skin_type'] if personal_info.get('skin_type') else ''}{' &nbsp;|&nbsp; 輪椅：' + personal_info['wheelchair'] if personal_info.get('wheelchair') else ''}</p>
    <p>資料期間：{data_start} 至 {data_end} &nbsp;|&nbsp; 總記錄數：{record_count:,} 筆</p>
  </div>
  <div class="stats">
    <div class="stat-item">
      <div class="value">{latest_height if latest_height else '—'}<span style="font-size:0.8rem">cm</span></div>
      <div class="label">身高</div>
    </div>
    <div class="stat-item">
      <div class="value">{latest_weight if latest_weight else '—'}<span style="font-size:0.8rem">kg</span></div>
      <div class="label">體重</div>
    </div>
    <div class="stat-item">
      <div class="value">{round(bmi, 1) if bmi else '—'}</div>
      <div class="label">BMI</div>
    </div>
    <div class="stat-item">
      <div class="value">{waist_circ[-1][1] if waist_circ else '—'}<span style="font-size:0.8rem">cm</span></div>
      <div class="label">腰圍</div>
    </div>
  </div>
</div>

<!-- ===== Granularity Selector ===== -->
<div style="text-align:right; margin-bottom:1rem;">
  <label style="font-size:0.85rem; color:var(--text-secondary); margin-right:0.5rem;">圖表時間粒度：</label>
  <select id="granSelector" onchange="switchGranularity(this.value)" style="padding:0.4rem 0.8rem; border-radius:8px; border:1px solid var(--border); font-size:0.85rem; background:var(--card); cursor:pointer;">
    <option value="day" {"selected" if GRANULARITY == "day" else ""}>日</option>
    <option value="week" {"selected" if GRANULARITY == "week" else ""}>週</option>
    <option value="month" {"selected" if GRANULARITY == "month" else ""}>月</option>
    <option value="quarter" {"selected" if GRANULARITY == "quarter" else ""}>季</option>
  </select>
</div>

<!-- ===== Summary Dashboard ===== -->
<div class="summary-grid">
  <div class="summary-card" style="border-color: {rhr_color}">
    <div class="card-label">靜息心率</div>
    <div class="card-value">{round(rhr_avg, 1) if rhr_avg else '—'} <span class="card-unit">bpm</span></div>
    <div class="card-status" style="background: {rhr_color}20; color: {rhr_color}">{rhr_status}</div>
    <div class="card-note">{rhr_note}</div>
    <div class="card-trend">近6月趨勢：{trend_text(rhr_trend, rhr_trend_pct)}</div>
  </div>

  <div class="summary-card" style="border-color: {spo2_color}">
    <div class="card-label">血氧飽和度</div>
    <div class="card-value">{round(spo2_avg, 1) if spo2_avg else '—'} <span class="card-unit">%</span></div>
    <div class="card-status" style="background: {spo2_color}20; color: {spo2_color}">{spo2_status}</div>
    <div class="card-note">{spo2_note}</div>
  </div>

  <div class="summary-card" style="border-color: {steps_color}">
    <div class="card-label">每日步數（近12月平均）</div>
    <div class="card-value">{f"{round(steps_avg):,}" if steps_avg else "—"} <span class="card-unit">步</span></div>
    <div class="card-status" style="background: {steps_color}20; color: {steps_color}">{steps_status}</div>
    <div class="card-note">{steps_note}</div>
    <div class="card-trend">近6月趨勢：{trend_text(steps_trend, steps_trend_pct, True)}</div>
  </div>

  <div class="summary-card" style="border-color: {sleep_color}">
    <div class="card-label">平均睡眠時長</div>
    <div class="card-value">{round(sleep_avg, 1) if sleep_avg else '—'} <span class="card-unit">小時</span></div>
    <div class="card-status" style="background: {sleep_color}20; color: {sleep_color}">{sleep_status}</div>
    <div class="card-note">{sleep_note}</div>
  </div>

  <div class="summary-card" style="border-color: {bp_color}">
    <div class="card-label">血壓</div>
    <div class="card-value">{int(bp_sys) if bp_sys else '—'}/{int(bp_dia) if bp_dia else '—'} <span class="card-unit">mmHg</span></div>
    <div class="card-status" style="background: {bp_color}20; color: {bp_color}">{bp_status}</div>
    <div class="card-note">{bp_note}</div>
  </div>

  <div class="summary-card" style="border-color: {vo2_color}">
    <div class="card-label">最大攝氧量 VO₂ Max</div>
    <div class="card-value">{round(latest_vo2, 1) if latest_vo2 else '—'} <span class="card-unit">mL/min·kg</span></div>
    <div class="card-status" style="background: {vo2_color}20; color: {vo2_color}">{vo2_status}</div>
    <div class="card-note">{vo2_note}</div>
  </div>

  <div class="summary-card" style="border-color: {bmi_color}">
    <div class="card-label">身體質量指數 BMI</div>
    <div class="card-value">{round(bmi, 1) if bmi else '—'}</div>
    <div class="card-status" style="background: {bmi_color}20; color: {bmi_color}">{bmi_status}</div>
    <div class="card-note">{bmi_note}</div>
  </div>

  <div class="summary-card" style="border-color: var(--primary)">
    <div class="card-label">心率變異性 HRV</div>
    <div class="card-value">{round(hrv_avg, 1) if hrv_avg else '—'} <span class="card-unit">ms</span></div>
    <div class="card-trend">近6月趨勢：{trend_text(hrv_trend, hrv_trend_pct, True)}</div>
  </div>
</div>

<!-- ===== Section: Heart Health ===== -->
<div class="section">
  <div class="section-title"><span class="icon">&#9829;</span> 心臟健康</div>

  <div class="two-col">
    <div class="chart-card">
      <h3>每月靜息心率趨勢</h3>
      <p class="chart-desc">靜息心率是在完全放鬆狀態下每分鐘心跳次數，反映心臟效率。AHA 一般標準為 60-100 bpm，規律運動者可低至 50 bpm 以上仍屬正常。持續低於 40 或高於 100 bpm 建議就醫評估。</p>
      <div class="chart-container">
        <canvas id="rhrChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>每月心率變異性 (HRV) 趨勢</h3>
      <p class="chart-desc">HRV 測量連續心跳之間的時間間隔變化（SDNN，單位毫秒）。較高的 HRV 代表自律神經系統調節能力較好，與壓力管理、恢復能力及整體健康相關。HRV 正常範圍因年齡差異極大（年輕人常見 50-100 ms，年長者 20-40 ms），故本報告不設閾值判定，建議關注個人長期趨勢。</p>
      <div class="chart-container">
        <canvas id="hrvChart"></canvas>
      </div>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>最大攝氧量 VO₂ Max 趨勢</h3>
      <p class="chart-desc">VO₂ Max 是身體在劇烈運動時能消耗的最大氧氣量，是心肺適能的黃金指標。參考值因年齡與性別而異（ACSM 體適能分級），數值隨年齡下降，每十年約降低 5-15%。上方摘要卡片的評估已依據您的年齡與性別進行校正。</p>
      <div class="chart-container">
        <canvas id="vo2Chart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>心率恢復力（運動後1分鐘心率下降）</h3>
      <p class="chart-desc">運動結束後 1 分鐘內心率下降的幅度。下降越多代表心臟恢復能力越好。≤12 bpm 與死亡風險增加相關（Cole et al. NEJM 1999，經統合分析確認）；&gt;18 bpm 為良好（Cleveland Clinic）；&gt;30 bpm 為優秀（運動醫學常用參考，非正式指引）。</p>
      <div class="chart-container">
        <canvas id="hrrChart"></canvas>
      </div>
    </div>
  </div>

  <div class="chart-card">
    <h3>每月心率總覽（平均 / 最低 / 最高）</h3>
    <p class="chart-desc">顯示每月心率的平均值、最低值與最高值範圍。最低值通常出現在深度睡眠時，最高值出現在高強度運動時。</p>
    <div class="chart-container">
      <canvas id="hrOverviewChart"></canvas>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>心臟相關指標摘要</h3>
      <div class="metric-row"><span class="metric-label">靜息心率（近12月均值）</span><span class="metric-value">{round(rhr_avg, 1) if rhr_avg else '—'} bpm</span></div>
      <div class="metric-row"><span class="metric-label">心率變異性 HRV（近12月均值）</span><span class="metric-value">{round(hrv_avg, 1) if hrv_avg else '—'} ms</span></div>
      <div class="metric-row"><span class="metric-label">最新 VO₂ Max</span><span class="metric-value">{round(latest_vo2, 1) if latest_vo2 else '—'} mL/min·kg</span></div>
      <div class="metric-row"><span class="metric-label">血壓</span><span class="metric-value">{f"{int(bp_sys)}/{int(bp_dia)} mmHg" if bp_sys else '—'}</span></div>
      {"<p style='font-size:0.75rem;color:var(--text-secondary);margin-top:0.1rem'>※ 此血壓分類基於最近一次測量記錄（2025 AHA/ACC 指引）。臨床血壓診斷需多次不同日測量確認。</p>" if bp_sys else ""}
      <div class="metric-row"><span class="metric-label">血糖（最近一筆）</span><span class="metric-value">{f"{int(blood_glucose[-1][1])} mg/dL（{blood_glucose[-1][0]}）" if blood_glucose else '—'}</span></div>
      {"<p style='font-size:0.75rem;color:var(--text-secondary);margin-top:0.1rem'>※ 血糖判讀需考量測量條件：空腹 <100 正常 / 100-125 糖尿病前期 / ≥126 糖尿病；隨機 <140 正常</p>" if blood_glucose else ""}
      <div class="metric-row"><span class="metric-label">高心率事件</span><span class="metric-value">{len(high_hr_events)} 次</span></div>
      <div class="metric-row"><span class="metric-label">低心率事件</span><span class="metric-value">{len(low_hr_events)} 次</span></div>
      <div class="metric-row"><span class="metric-label">低心肺適能事件</span><span class="metric-value">{len(low_cardio_events)} 次</span></div>
    </div>
    <div class="chart-card">
      <h3>心電圖 (ECG) 記錄</h3>
      {"<div class='metric-row'><span class='metric-label'>記錄日期</span><span class='metric-value'>" + ecg_data['date'] + "</span></div><div class='metric-row'><span class='metric-label'>分類結果</span><span class='metric-value'>" + ecg_data['classification'] + "</span></div><div class='metric-row'><span class='metric-label'>裝置</span><span class='metric-value'>" + ecg_data['device'] + "</span></div><div class='metric-row'><span class='metric-label'>取樣頻率</span><span class='metric-value'>" + ecg_data['sample_rate'] + "</span></div>" if ecg_data else "<p style='color:var(--text-secondary)'>無心電圖記錄</p>"}
      {f'<p class="chart-desc">5 秒心電圖波形（Lead I），取自記錄中段。典型竇性心律應可見規律的 P-QRS-T 波形。</p><div class="ecg-container"><canvas id="ecgChart"></canvas></div>' if ecg_data and ecg_window_mv else ''}
      {f'''<div class="alert-box info" style="margin-top:1rem">ECG 記錄顯示<b>竇性心律</b>，為正常的心律模式。</div>''' if ecg_data and '竇性' in ecg_data.get('classification', '') else ''}
    </div>
  </div>

  {"<div class='alert-box'>注意：共記錄 " + str(len(high_hr_events)) + " 次高心率事件與 " + str(len(low_hr_events)) + " 次低心率事件。高心率事件多發生於運動期間，低心率事件可能發生於深度睡眠時。若頻繁發生且伴隨不適症狀，建議諮詢心臟科醫師。</div>" if high_hr_events or low_hr_events else ''}
</div>

<!-- ===== Section: Physical Activity ===== -->
<div class="section">
  <div class="section-title"><span class="icon">&#127939;</span> 體能活動</div>

  <div class="chart-card">
    <h3>每日步數趨勢（月平均）</h3>
    <p class="chart-desc">每月的每日平均步數。研究顯示每日 7,000 步可顯著降低全因死亡及多項慢性病風險（2025 Lancet 統合分析），效益最大斜率出現在 3,000-7,000 步之間，超過此範圍後效益遞減但並未完全停滯。</p>
    <div class="chart-container">
      <canvas id="stepsChart"></canvas>
    </div>
  </div>

  <div class="chart-card">
    <h3>每日步行/跑步距離趨勢（月平均）</h3>
    <p class="chart-desc">每月的每日平均步行與跑步距離（公里）。此數據來自 iPhone 和 Apple Watch 的動作感測器，反映日常移動量。</p>
    <div class="chart-container">
      <canvas id="distanceChart"></canvas>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>每日運動分鐘數（月平均）</h3>
      <p class="chart-desc">Apple Watch 偵測到的每日運動時間（心率達到快走以上強度）。WHO 2020 指引建議每週 150-300 分鐘中等強度或 75-150 分鐘高強度有氧運動，加上每週至少 2 天肌力訓練。以最低標準計算，每日約需 22 分鐘中等強度活動。</p>
      <div class="chart-container">
        <canvas id="exerciseChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>每月體能訓練次數</h3>
      <div class="chart-container">
        <canvas id="workoutCountChart"></canvas>
      </div>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>每日體力消耗指數（月平均）</h3>
      <p class="chart-desc">Apple Watch 評估的綜合體力消耗程度。此指標綜合考量心率、動作強度與持續時間等因素，反映整體身體負荷。</p>
      <div class="chart-container">
        <canvas id="effortChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>每月自行車距離</h3>
      <p class="chart-desc">每月透過自行車運動累積的總距離（公里）。自行車是低衝擊的有氧運動，對關節壓力較小但心肺訓練效果佳。</p>
      <div class="chart-container">
        <canvas id="cyclingDistChart"></canvas>
      </div>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>每日爬樓層數（月平均）</h3>
      <p class="chart-desc">每日爬升的樓層數（約 3 公尺為一層）。爬樓梯是良好的日常有氧運動，有助於增強心肺功能與下肢肌力。</p>
      <div class="chart-container">
        <canvas id="flightsChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>每日基礎代謝消耗（月平均）</h3>
      <p class="chart-desc">身體在靜息狀態下維持基本生理功能所消耗的熱量（大卡）。受體重、年齡、肌肉量等因素影響。</p>
      <div class="chart-container">
        <canvas id="basalEnergyChart"></canvas>
      </div>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>每日活動消耗熱量（月平均）</h3>
      <p class="chart-desc">透過運動和日常活動所消耗的熱量（大卡），不含基礎代謝。此為 Apple Watch 活動圓環（Move Ring）追蹤的核心指標。</p>
      <div class="chart-container">
        <canvas id="activeEnergyChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>每日站立時間（月平均）</h3>
      <p class="chart-desc">每日站立活動的累計分鐘數。久坐不動會增加心血管疾病風險。研究建議每小時至少站起活動 1-2 分鐘。</p>
      <div class="chart-container">
        <canvas id="standTimeChart"></canvas>
      </div>
    </div>
  </div>

  <div class="chart-card">
    <h3>體能訓練概覽</h3>
    <div style="display:flex; gap:2rem; flex-wrap:wrap; margin-bottom:1rem; justify-content:center;">
      <div style="text-align:center"><div style="font-size:2rem;font-weight:700;color:var(--primary)">{total_workout_count}</div><div style="font-size:0.8rem;color:var(--text-secondary)">總訓練次數</div></div>
      <div style="text-align:center"><div style="font-size:2rem;font-weight:700;color:var(--orange)">{round(total_workout_duration/60, 1)}</div><div style="font-size:0.8rem;color:var(--text-secondary)">總時數（小時）</div></div>
      <div style="text-align:center"><div style="font-size:2rem;font-weight:700;color:var(--green)">{round(total_workout_distance, 1)}</div><div style="font-size:0.8rem;color:var(--text-secondary)">總距離（公里）</div></div>
      <div style="text-align:center"><div style="font-size:2rem;font-weight:700;color:var(--red)">{round(total_workout_calories):,}</div><div style="font-size:0.8rem;color:var(--text-secondary)">總消耗（大卡）</div></div>
      <div style="text-align:center"><div style="font-size:2rem;font-weight:700;color:var(--purple)">{workout_routes_count}</div><div style="font-size:0.8rem;color:var(--text-secondary)">GPS 路線記錄</div></div>
    </div>
    <div class="workout-grid">
"""

for wtype, data in sorted(workout_by_type.items(), key=lambda x: -x[1]['count']):
    zh_name = wtype_zh.get(wtype, wtype)
    avg_dur = round(data['total_duration'] / data['count'], 1) if data['count'] > 0 else 0
    avg_dist = round(data['total_distance'] / data['count'], 2) if data['count'] > 0 else 0
    html += f"""      <div class="workout-card">
        <div class="wk-type">{zh_name}</div>
        <div class="wk-count">{data['count']}</div>
        <div class="wk-detail">平均 {avg_dur} 分鐘 / {avg_dist} 公里</div>
      </div>
"""

html += """    </div>
"""

# Add workout event summary if available
if workout_event_counts:
    html += """    <div style="margin-top:1rem; padding-top:0.75rem; border-top:1px solid var(--border)">
      <h4 style="font-size:0.9rem; color:var(--text-secondary); margin-bottom:0.5rem">訓練事件統計</h4>
      <div style="display:flex; gap:1.5rem; flex-wrap:wrap; justify-content:center; font-size:0.85rem">
"""
    for etype, count in workout_event_counts.most_common():
        zh = wevent_zh.get(etype, etype)
        html += f'        <span><b>{count:,}</b> {zh}</span>\n'
    html += """      </div>
    </div>
"""

html += """  </div>

  <!-- Activity Rings -->
  <div class="chart-card">
    <h3>活動紀錄圓環完成率</h3>
    <p class="chart-desc">Apple Watch 三大圓環的每月完成率：活動（消耗卡路里目標）、運動（運動分鐘目標）、站立（每小時站起活動目標）。100% 表示當月每天都達成該目標。</p>
    <div class="ring-container">
      <div class="ring-item">
        <div class="ring-pct" style="color:var(--red)">""" + f"""{ring_move_pct}%</div>
        <div class="ring-label">活動 (Move)</div>
      </div>
      <div class="ring-item">
        <div class="ring-pct" style="color:var(--green)">{ring_exercise_pct}%</div>
        <div class="ring-label">運動 (Exercise)</div>
      </div>
      <div class="ring-item">
        <div class="ring-pct" style="color:var(--blue)">{ring_stand_pct}%</div>
        <div class="ring-label">站立 (Stand)</div>
      </div>
    </div>
    <p style="text-align:center; font-size:0.85rem; color:var(--text-secondary)">統計期間共 {ring_data['total']} 天</p>
    <div class="chart-container">
      <canvas id="ringChart"></canvas>
    </div>
  </div>
</div>

<!-- ===== Section: Sleep ===== -->
<div class="section">
  <div class="section-title"><span class="icon">&#127769;</span> 睡眠分析</div>

  <div class="chart-card">
    <h3>每月平均睡眠時長</h3>
    <p class="chart-desc">每月的每晚平均睡眠時長。美國國家睡眠基金會建議成人每晚睡眠 7-9 小時。虛線為您設定的睡眠目標。</p>
    <div class="chart-container">
      <canvas id="sleepDurationChart"></canvas>
    </div>
  </div>

  <div class="chart-card">
    <h3>睡眠階段分布（月平均）</h3>
    <p class="chart-desc">Apple Watch 偵測的四種睡眠階段：核心睡眠（佔最大比例，身體基本恢復）、深層睡眠（身體修復與免疫增強，年輕成人理想佔比約 15-20%，隨年齡遞減至 5-10% 屬正常老化）、REM 睡眠（大腦記憶整合與情緒處理，理想佔比 20-25%）、清醒時間。</p>
    <div class="chart-container">
      <canvas id="sleepStagesChart"></canvas>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>睡眠期間手腕溫度變化</h3>
      <p class="chart-desc">相對於個人基線的手腕溫度偏差（Apple Watch 約需 5 晚建立基線）。正值表示高於基線、負值表示低於基線，非絕對體溫。此偏差可能因月經週期、疾病、環境溫度等因素變化，持續正向偏移可作為身體狀態變化的早期參考。</p>
      <div class="chart-container">
        <canvas id="wristTempChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>睡眠呼吸中斷</h3>
      <p class="chart-desc">Apple Watch 透過加速度計偵測的睡眠期間呼吸中斷次數。此數值與臨床呼吸中止低通氣指數（AHI）並非等同指標，不應直接對照 AHI 分級做診斷。若 Apple Watch 持續發出睡眠呼吸中止通知，建議接受正式睡眠檢測（居家睡眠檢測 HSAT 或多導睡眠圖 PSG）以取得確切 AHI 數值。</p>
      <div class="chart-container">
        <canvas id="breathDistChart"></canvas>
      </div>
    </div>
  </div>

  <div class="chart-card">
    <h3>睡眠指標摘要</h3>
    <div class="metric-row"><span class="metric-label">平均睡眠時長（近12月）</span><span class="metric-value">{round(sleep_avg, 1) if sleep_avg else '—'} 小時</span></div>
    <div class="metric-row"><span class="metric-label">睡眠目標</span><span class="metric-value">{sleep_duration_goal} 小時</span></div>
    <div class="metric-row"><span class="metric-label">有效睡眠夜數（總計）</span><span class="metric-value">{len(valid_nights):,} 晚</span></div>
"""

# Add sleep stage breakdown if available
if sleep_months_with_stages:
    recent_stage_months = sleep_months_with_stages[-6:]
    all_core = [v for m in recent_stage_months for v in monthly_sleep[m].get('core', [])]
    all_deep = [v for m in recent_stage_months for v in monthly_sleep[m].get('deep', [])]
    all_rem = [v for m in recent_stage_months for v in monthly_sleep[m].get('rem', [])]
    all_awake = [v for m in recent_stage_months for v in monthly_sleep[m].get('awake', [])]
    html += f"""    <div class="metric-row"><span class="metric-label">核心睡眠（近6月均值）</span><span class="metric-value">{round(safe_mean(all_core), 1) if all_core else '—'} 小時</span></div>
    <div class="metric-row"><span class="metric-label">深層睡眠（近6月均值）</span><span class="metric-value">{round(safe_mean(all_deep), 1) if all_deep else '—'} 小時</span></div>
    <div class="metric-row"><span class="metric-label">REM 睡眠（近6月均值）</span><span class="metric-value">{round(safe_mean(all_rem), 1) if all_rem else '—'} 小時</span></div>
    <div class="metric-row"><span class="metric-label">清醒時間（近6月均值）</span><span class="metric-value">{round(safe_mean(all_awake) * 60, 0) if all_awake else '—'} 分鐘</span></div>
"""

html += """  </div>
</div>

<!-- ===== Section: Respiratory ===== -->
<div class="section">
  <div class="section-title"><span class="icon">&#127905;</span> 呼吸與血氧</div>

  <div class="two-col">
    <div class="chart-card">
      <h3>每月血氧飽和度 SpO₂ 趨勢</h3>
      <p class="chart-desc">血氧飽和度表示血液中攜帶氧氣的血紅蛋白比例。正常值為 95-100%，低於 95% 可能代表呼吸功能異常，低於 90% 需要立即就醫。</p>
      <div class="chart-container">
        <canvas id="spo2Chart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>每月呼吸速率趨勢</h3>
      <p class="chart-desc">靜息時每分鐘呼吸次數。成人正常範圍為 12-20 次/分鐘。持續偏高可能與焦慮、肺部疾病或心臟問題有關。</p>
      <div class="chart-container">
        <canvas id="respChart"></canvas>
      </div>
    </div>
  </div>
</div>

<!-- ===== Section: Body ===== -->
<div class="section">
  <div class="section-title"><span class="icon">&#9878;</span> 身體測量</div>

  <div class="two-col">
    <div class="chart-card">
      <h3>體重變化</h3>
      <p class="chart-desc">體重的長期變化趨勢。短期波動屬正常（水分、飲食），應關注長期趨勢。</p>
      <div class="chart-container">
        <canvas id="weightChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>身體測量記錄</h3>
      <table class="data-table">
        <thead><tr><th>項目</th><th>數值</th><th>日期</th></tr></thead>
        <tbody>
"""

# Add body measurement records
for date, val in height_records:
    html += f"          <tr><td>身高</td><td>{val} cm</td><td>{date}</td></tr>\n"
for date, val in body_mass_timeline:
    html += f"          <tr><td>體重</td><td>{val} kg</td><td>{date}</td></tr>\n"
for date, val in waist_circ:
    html += f"          <tr><td>腰圍</td><td>{val} cm</td><td>{date}</td></tr>\n"
for date, val in blood_glucose:
    html += f"          <tr><td>血糖</td><td>{val} mg/dL</td><td>{date}</td></tr>\n"
if bp_records['systolic']:
    for i, (date, val) in enumerate(bp_records['systolic']):
        dia = bp_records['diastolic'][i][1] if i < len(bp_records['diastolic']) else '—'
        html += f"          <tr><td>血壓</td><td>{int(val)}/{int(dia)} mmHg</td><td>{date}</td></tr>\n"

html += """        </tbody>
      </table>
    </div>
  </div>
</div>

<!-- ===== Section: Mobility ===== -->
<div class="section">
  <div class="section-title"><span class="icon">&#128694;</span> 行動能力</div>

  <div class="two-col">
    <div class="chart-card">
      <h3>步行穩定性</h3>
      <p class="chart-desc">Apple 使用加速度計和陀螺儀評估步行時的平衡與穩定性。Apple 將結果分為「正常 (OK)」、「偏低 (Low)」和「非常低 (Very Low)」三級。較低的穩定性與跌倒風險增加相關，若持續顯示「偏低」或「非常低」，建議諮詢醫師評估。</p>
      <div class="chart-container">
        <canvas id="steadinessChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>六分鐘步行測試</h3>
      <p class="chart-desc">估算您在 6 分鐘內能步行的最大距離，是評估心肺功能與整體體能的臨床指標。健康成人通常可達 400-700 公尺。</p>
      <div class="chart-container">
        <canvas id="sixMinChart"></canvas>
      </div>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>每月步行速度</h3>
      <p class="chart-desc">日常步行時的平均速度。步行速度是整體健康的重要指標，研究顯示較快的步行速度與較長的預期壽命相關。</p>
      <div class="chart-container">
        <canvas id="walkSpeedChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>每月步幅</h3>
      <p class="chart-desc">每步的平均長度。步幅受身高、步行速度和肌肉力量影響。步幅縮短可能反映肌力下降或關節問題。</p>
      <div class="chart-container">
        <canvas id="stepLengthChart"></canvas>
      </div>
    </div>
  </div>
  <div class="two-col">
    <div class="chart-card">
      <h3>步行不對稱性</h3>
      <p class="chart-desc">左右腳步行時間差異的百分比。理想值接近 0%，持續大於 10% 可能暗示肌力不平衡、關節問題或受傷。</p>
      <div class="chart-container">
        <canvas id="asymmetryChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>雙腳支撐時間比例</h3>
      <p class="chart-desc">步行時雙腳同時著地的時間佔比。較低的雙腳支撐比例代表步行更有效率、平衡更好。正常步行時約 20-30%，步速減慢時可升至 35-40%。</p>
      <div class="chart-container">
        <canvas id="doubleSupportChart"></canvas>
      </div>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>上樓速度</h3>
      <p class="chart-desc">爬樓梯時的垂直上升速度（公尺/秒）。反映下肢肌力與心肺功能，是老年人跌倒風險的預測指標之一。</p>
      <div class="chart-container">
        <canvas id="stairAscentChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>下樓速度</h3>
      <p class="chart-desc">下樓梯時的垂直下降速度（公尺/秒）。需要良好的膝關節控制力與平衡感，速度過慢可能反映關節或平衡問題。</p>
      <div class="chart-container">
        <canvas id="stairDescentChart"></canvas>
      </div>
    </div>
  </div>

  <div class="chart-card">
    <h3>步行時平均心率</h3>
    <p class="chart-desc">日常步行期間的平均心率。隨著心肺功能提升，同等步行強度下的心率會逐漸降低，反映身體效率的改善。</p>
    <div class="chart-container">
      <canvas id="walkHRChart"></canvas>
    </div>
  </div>

</div>

<!-- ===== Section: Running ===== -->
<div class="section">
  <div class="section-title"><span class="icon">&#127939;</span> 跑步指標</div>

  <div class="two-col">
    <div class="chart-card">
      <h3>跑步速度</h3>
      <p class="chart-desc">跑步時的平均速度（公里/小時）。追蹤跑步速度的變化有助於評估訓練成效與體能進步。</p>
      <div class="chart-container">
        <canvas id="runSpeedChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>跑步功率</h3>
      <p class="chart-desc">跑步時的輸出功率（瓦特）。功率結合了速度、坡度和風阻等因素，是比配速更客觀的跑步強度指標。</p>
      <div class="chart-container">
        <canvas id="runPowerChart"></canvas>
      </div>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>跑步步幅</h3>
      <p class="chart-desc">跑步時每步的長度（公分）。步幅受速度、疲勞和跑步技術影響。過大的步幅可能增加受傷風險。</p>
      <div class="chart-container">
        <canvas id="runStrideChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>觸地時間</h3>
      <p class="chart-desc">每步腳掌接觸地面的時間（毫秒）。較短的觸地時間通常代表更好的跑步效率。菁英跑者約 200ms 以下，休閒跑者約 250-300ms。</p>
      <div class="chart-container">
        <canvas id="groundContactChart"></canvas>
      </div>
    </div>
  </div>

  <div class="chart-card">
    <h3>垂直振幅</h3>
    <p class="chart-desc">跑步時身體的上下彈跳幅度（公分）。振幅越小代表跑步越有效率，能量更多用於前進而非上下跳動。一般為 6-13 cm。</p>
    <div class="chart-container">
      <canvas id="oscillationChart"></canvas>
    </div>
  </div>
</div>

<!-- ===== Section: Lifestyle ===== -->
<div class="section">
  <div class="section-title"><span class="icon">&#9728;</span> 生活型態</div>

  <div class="two-col">
    <div class="chart-card">
      <h3>每月正念時間</h3>
      <p class="chart-desc">透過冥想或正念 App 記錄的專注放鬆時間。研究顯示規律的正念練習有助於降低壓力、改善注意力和睡眠品質。</p>
      <div class="chart-container">
        <canvas id="mindfulChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>每日日光照射時間（月平均）</h3>
      <p class="chart-desc">每日在戶外接受自然光照射的時間。充足的日光有助於維生素 D 合成、調節晝夜節律和改善情緒。研究建議每天至少 20-30 分鐘的戶外光照。</p>
      <div class="chart-container">
        <canvas id="daylightChart"></canvas>
      </div>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>環境音量暴露（月平均）</h3>
      <p class="chart-desc">周圍環境的平均音量等級。WHO 建議長期暴露上限為 80 dB（每週 40 小時內）；NIOSH 職業標準為 85 dBA（每日 8 小時）。虛線為 Apple 及 WHO 採用的 80 dB 長期暴露參考上限。</p>
      <div class="chart-container">
        <canvas id="audioChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>耳機音量暴露（月平均）</h3>
      <p class="chart-desc">使用耳機時的平均音量等級。WHO「Make Listening Safe」倡議建議：成人每週在 80 dB 下的累計聆聽時間不超過 40 小時，每增加 3 dB 安全時間減半。虛線為 80 dB 參考上限。</p>
      <div class="chart-container">
        <canvas id="headphoneChart"></canvas>
      </div>
    </div>
  </div>

  <div class="chart-card">
    <h3>每月洗手次數</h3>
    <p class="chart-desc">Apple Watch 偵測到的洗手次數。良好的手部衛生是預防傳染病最簡單有效的方法之一。</p>
    <div class="chart-container">
      <canvas id="handwashChart"></canvas>
    </div>
  </div>

  <div class="two-col">
    <div class="chart-card">
      <h3>環境降噪量趨勢</h3>
      <p class="chart-desc">Apple Watch 偵測環境噪音後主動降低的音量幅度（dBASPL）。此功能在環境音量超過安全閾值時觸發，保護聽力免受持續高噪音傷害。</p>
      <div class="chart-container">
        <canvas id="soundReductionChart"></canvas>
      </div>
    </div>
    <div class="chart-card">
      <h3>音量超標事件次數</h3>
      <p class="chart-desc">環境噪音短暫超過安全限制（通常 80 dB）的次數。頻繁的超標事件可能代表您經常處於高噪音環境，長期下來會增加聽力損傷風險。</p>
      <div class="chart-container">
        <canvas id="audioEventsChart"></canvas>
      </div>
    </div>
  </div>

  <div class="chart-card">
    <h3>每小時站立率分布</h3>
    <p class="chart-desc">每個小時中，您實際站起活動的比例（%）。Apple Watch 每小時偵測一次，若該小時內有站起並活動至少 1 分鐘則記為「已站立」。此圖可觀察您一天中哪些時段最容易久坐。</p>
    <p style="font-size:0.85rem; color:var(--text-secondary); margin-bottom:0.5rem">""" + f"""總記錄 {stand_hour_total_count:,} 小時 / 已站立 {stand_hour_stood_count:,} 小時（{stand_hour_pct}%）""" + """</p>
    <div class="chart-container">
      <canvas id="standHourChart"></canvas>
    </div>
  </div>
</div>

<!-- ===== Section: Vision ===== -->
"""

# Add vision prescription section if data exists
if vision_prescriptions:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#128065;</span> 視力紀錄</div>
  <div class="chart-card">
    <h3>眼鏡處方紀錄</h3>
    <p class="chart-desc">Apple Health 中儲存的視力處方資料。球面度數 (SPH) 表示近視（負值）或遠視（正值）程度；散光度數 (CYL) 表示角膜不規則程度；軸度 (Axis) 表示散光方向。定期更新處方有助於追蹤視力變化趨勢。</p>
    <table class="data-table">
      <thead><tr><th>日期</th><th>類型</th><th>右眼 SPH</th><th>右眼 CYL</th><th>右眼 Axis</th><th>左眼 SPH</th><th>左眼 CYL</th><th>左眼 Axis</th></tr></thead>
      <tbody>
"""
    vp_type_zh = {'glasses': '眼鏡', 'contacts': '隱形眼鏡'}
    for vp in vision_prescriptions:
        html += f"        <tr><td>{vp['date']}</td><td>{vp_type_zh.get(vp['type'], vp['type'])}</td>"
        html += f"<td>{vp.get('right_sphere', '—')}D</td><td>{vp.get('right_cylinder', '—')}D</td><td>{vp.get('right_axis', '—')}°</td>"
        html += f"<td>{vp.get('left_sphere', '—')}D</td><td>{vp.get('left_cylinder', '—')}D</td><td>{vp.get('left_axis', '—')}°</td></tr>\n"
    html += """      </tbody>
    </table>
  </div>
</div>
"""
else:
    html += ""

# ===== NEW: Body Composition Section =====
if has_body_composition:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#9878;</span> 身體組成</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>體脂肪率變化</h3>
      <p class="chart-desc">體脂肪佔體重的百分比。成年男性正常範圍約 10-20%，女性約 18-28%。過高的體脂率與心血管疾病、糖尿病等慢性病風險增加相關。</p>
      <div class="chart-container"><canvas id="bodyFatChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>淨體重（去脂體重）變化</h3>
      <p class="chart-desc">除去脂肪後的體重，包含肌肉、骨骼、水分等。淨體重增加通常代表肌肉量提升，是力量訓練成效的重要指標。</p>
      <div class="chart-container"><canvas id="leanMassChart"></canvas></div>
    </div>
  </div>
"""
    if body_temp_records:
        html += """  <div class="chart-card">
    <h3>體溫紀錄</h3>
    <p class="chart-desc">基礎體溫的變化趨勢。正常體溫約 36.1-37.2°C。持續偏高可能代表感染或發炎。</p>
    <div class="chart-container"><canvas id="bodyTempChart"></canvas></div>
  </div>
"""
    html += "</div>\n"

# ===== NEW: Cardiac Alerts (extend Heart section) =====
if has_afib:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#9829;</span> 心房顫動監測</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>心房顫動負擔趨勢</h3>
      <p class="chart-desc">Apple Watch 估算的心房顫動（AFib）時間佔比。較高的百分比代表心臟節律不規則的時間更長。若持續偏高，請諮詢心臟科醫師。</p>
      <div class="chart-container"><canvas id="afibChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>心律不整事件</h3>
"""
    html += f"""      <div class="metric-row"><span class="metric-label">心律不整偵測事件</span><span class="metric-value">{len(irregular_rhythm_events)} 次</span></div>
"""
    if irregular_rhythm_events:
        html += f"""      <div class="alert-box danger">Apple Watch 共偵測到 <b>{len(irregular_rhythm_events)}</b> 次心律不整事件。若您未曾就此事件諮詢醫師，建議安排心臟科檢查。</div>
"""
    else:
        html += """      <p style="color:var(--text-secondary)">未偵測到心律不整事件。</p>
"""
    html += """    </div>
  </div>
</div>
"""

# ===== NEW: Swimming Section =====
if has_swimming:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#127946;</span> 游泳</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>每日游泳距離（月平均）</h3>
      <p class="chart-desc">每月的每日平均游泳距離（公尺）。游泳是全身性有氧運動，對關節壓力極小但對心肺功能訓練效果極佳。</p>
      <div class="chart-container"><canvas id="swimDistChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>每日游泳划水次數（月平均）</h3>
      <p class="chart-desc">每月的每日平均划水次數。追蹤划水次數與距離的比值有助於評估游泳效率。</p>
      <div class="chart-container"><canvas id="swimStrokesChart"></canvas></div>
    </div>
  </div>
</div>
"""

# ===== NEW: Cycling Advanced Section =====
if has_cycling_advanced:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#128690;</span> 自行車進階指標</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>自行車速度趨勢</h3>
      <p class="chart-desc">騎乘時的平均速度（公里/小時）。速度的提升反映體能進步和騎乘效率的改善。</p>
      <div class="chart-container"><canvas id="cycleSpeedChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>自行車功率趨勢</h3>
      <p class="chart-desc">騎乘時的輸出功率（瓦特）。功率是衡量騎乘強度最客觀的指標，不受風速、坡度等因素影響。</p>
      <div class="chart-container"><canvas id="cyclePowerChart"></canvas></div>
    </div>
  </div>
  <div class="two-col">
    <div class="chart-card">
      <h3>自行車踏頻趨勢</h3>
      <p class="chart-desc">每分鐘踏板迴轉數（RPM）。最佳踏頻因人而異，一般建議維持在 80-100 RPM 以減少關節壓力並提升效率。</p>
      <div class="chart-container"><canvas id="cycleCadenceChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>功能性閾值功率 (FTP) 變化</h3>
      <p class="chart-desc">FTP 是您能持續維持 1 小時的最大功率，是自行車訓練的核心指標。FTP 提升代表有氧耐力的進步。</p>
      <div class="chart-container"><canvas id="ftpChart"></canvas></div>
    </div>
  </div>
</div>
"""

# ===== NEW: Nutrition Section =====
if has_nutrition:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#127858;</span> 營養攝取</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>每日攝取熱量（月平均）</h3>
      <p class="chart-desc">透過飲食追蹤 App 記錄的每日攝取總熱量。將攝取量與活動消耗對比，可評估能量平衡狀態。</p>
      <div class="chart-container"><canvas id="dietEnergyChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>每日水分攝取（月平均）</h3>
      <p class="chart-desc">每日飲水量（毫升）。一般建議成人每日攝取 2,000-2,500 mL 的水分，運動量大或天氣炎熱時需更多。</p>
      <div class="chart-container"><canvas id="dietWaterChart"></canvas></div>
    </div>
  </div>
"""
    # Macronutrients
    if daily_dietary_protein or daily_dietary_carbs or daily_dietary_fat:
        html += """  <div class="chart-card">
    <h3>巨量營養素攝取（月平均）</h3>
    <p class="chart-desc">每日蛋白質、碳水化合物與脂肪攝取量（公克）。一般建議蛋白質佔總熱量 10-35%、碳水 45-65%、脂肪 20-35%。</p>
    <div class="chart-container"><canvas id="macroChart"></canvas></div>
  </div>
"""
    # Micronutrient summary table
    micro_data = {
        '維生素 A (mcg)': daily_dietary_vitamin_a, '維生素 B1/硫胺素 (mg)': daily_dietary_thiamin,
        '維生素 B2/核黃素 (mg)': daily_dietary_riboflavin, '維生素 B3/菸鹼酸 (mg)': daily_dietary_niacin,
        '維生素 B5/泛酸 (mg)': daily_dietary_pantothenic, '維生素 B6 (mg)': daily_dietary_vitamin_b6,
        '維生素 B7/生物素 (mcg)': daily_dietary_biotin, '維生素 B12 (mcg)': daily_dietary_vitamin_b12,
        '維生素 C (mg)': daily_dietary_vitamin_c, '維生素 D (mcg)': daily_dietary_vitamin_d,
        '維生素 E (mg)': daily_dietary_vitamin_e, '維生素 K (mcg)': daily_dietary_vitamin_k,
        '葉酸 (mcg)': daily_dietary_folate,
        '鈣 (mg)': daily_dietary_calcium, '鐵 (mg)': daily_dietary_iron,
        '鉀 (mg)': daily_dietary_potassium, '鎂 (mg)': daily_dietary_magnesium,
        '鋅 (mg)': daily_dietary_zinc, '硒 (mcg)': daily_dietary_selenium,
        '磷 (mg)': daily_dietary_phosphorus, '碘 (mcg)': daily_dietary_iodine,
        '銅 (mg)': daily_dietary_copper, '錳 (mg)': daily_dietary_manganese,
        '鉻 (mcg)': daily_dietary_chromium, '鉬 (mcg)': daily_dietary_molybdenum,
        '氯 (mg)': daily_dietary_chloride,
        '糖 (g)': daily_dietary_sugar, '膳食纖維 (g)': daily_dietary_fiber,
        '飽和脂肪 (g)': daily_dietary_fat_sat, '單元不飽和脂肪 (g)': daily_dietary_fat_mono,
        '多元不飽和脂肪 (g)': daily_dietary_fat_poly,
        '鈉 (mg)': daily_dietary_sodium, '咖啡因 (mg)': daily_dietary_caffeine,
        '膽固醇 (mg)': daily_dietary_cholesterol,
    }
    has_micro = any(v for v in micro_data.values())
    if has_micro:
        html += """  <div class="chart-card">
    <h3>微量營養素攝取（每日平均）</h3>
    <p class="chart-desc">各項維生素與礦物質的每日平均攝取量。數據來自飲食追蹤 App 的紀錄。</p>
    <table class="data-table">
      <thead><tr><th>營養素</th><th>每日平均</th><th>記錄天數</th></tr></thead>
      <tbody>
"""
        for name, data in micro_data.items():
            if data:
                avg = round(sum(data.values()) / len(data), 1)
                html += f"        <tr><td>{name}</td><td>{avg}</td><td>{len(data)} 天</td></tr>\n"
        html += """      </tbody>
    </table>
  </div>
"""
    html += "</div>\n"

# ===== NEW: Pulmonary Section =====
if has_pulmonary:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#127905;</span> 肺功能檢測</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>第一秒用力呼氣容積 (FEV1)</h3>
      <p class="chart-desc">用力呼氣時第一秒內呼出的氣體量（公升）。是評估氣道阻塞程度的重要指標。正常值因年齡、身高和性別而異。</p>
      <div class="chart-container"><canvas id="fev1Chart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>用力肺活量 (FVC)</h3>
      <p class="chart-desc">用力呼氣所能呼出的最大氣體量（公升）。FVC 降低可能暗示限制性肺疾病。FEV1/FVC 比值是診斷阻塞性肺疾病的關鍵指標。</p>
      <div class="chart-container"><canvas id="fvcChart"></canvas></div>
    </div>
  </div>
  <div class="chart-card">
    <h3>尖峰呼氣流速 (PEF)</h3>
    <p class="chart-desc">用力呼氣時的最大氣流速度（公升/分鐘）。常用於氣喘患者的日常監測。PEF 的變異度大可能代表氣喘控制不佳。</p>
    <div class="chart-container"><canvas id="pefChart"></canvas></div>
  </div>
</div>
"""

# ===== NEW: Reproductive Health Section =====
if has_reproductive:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#9792;</span> 生殖健康</div>
"""
    if monthly_basal_body_temp:
        html += """  <div class="chart-card">
    <h3>基礎體溫趨勢</h3>
    <p class="chart-desc">睡醒後立即測量的體溫。基礎體溫在排卵後會上升約 0.2-0.5°C，可用於推斷排卵時間與黃體期。</p>
    <div class="chart-container"><canvas id="bbtChart"></canvas></div>
  </div>
"""
    if menstrual_flow_records:
        html += """  <div class="chart-card">
    <h3>月經紀錄</h3>
    <p class="chart-desc">月經週期的流量與日期紀錄。追蹤月經規律性有助於了解生殖健康狀態。</p>
    <table class="data-table">
      <thead><tr><th>日期</th><th>流量</th></tr></thead>
      <tbody>
"""
        for date, val in menstrual_flow_records[-30:]:  # Show last 30 records
            html += f"        <tr><td>{date}</td><td>{menstrual_flow_zh.get(val, val)}</td></tr>\n"
        html += """      </tbody>
    </table>
"""
        if len(menstrual_flow_records) > 30:
            html += f'    <p style="font-size:0.8rem; color:var(--text-secondary)">顯示最近 30 筆，共 {len(menstrual_flow_records)} 筆紀錄</p>\n'
        html += "  </div>\n"
    if ovulation_test_records:
        html += """  <div class="chart-card">
    <h3>排卵檢測紀錄</h3>
    <table class="data-table">
      <thead><tr><th>日期</th><th>結果</th></tr></thead>
      <tbody>
"""
        for date, val in ovulation_test_records[-20:]:
            html += f"        <tr><td>{date}</td><td>{ovulation_zh.get(val, val)}</td></tr>\n"
        html += """      </tbody>
    </table>
  </div>
"""
    if pregnancy_test_records:
        html += """  <div class="chart-card">
    <h3>驗孕紀錄</h3>
    <table class="data-table">
      <thead><tr><th>日期</th><th>結果</th></tr></thead>
      <tbody>
"""
        for date, val in pregnancy_test_records:
            html += f"        <tr><td>{date}</td><td>{pregnancy_test_zh.get(val, val)}</td></tr>\n"
        html += """      </tbody>
    </table>
  </div>
"""
    if progesterone_test_records:
        html += """  <div class="chart-card">
    <h3>黃體素檢測紀錄</h3>
    <table class="data-table">
      <thead><tr><th>日期</th><th>結果</th></tr></thead>
      <tbody>
"""
        for date, val in progesterone_test_records:
            html += f"        <tr><td>{date}</td><td>{progesterone_test_zh.get(val, val)}</td></tr>\n"
        html += """      </tbody>
    </table>
  </div>
"""
    if cervical_mucus_records:
        html += """  <div class="chart-card">
    <h3>子宮頸黏液紀錄</h3>
    <table class="data-table">
      <thead><tr><th>日期</th><th>狀態</th></tr></thead>
      <tbody>
"""
        for date, val in cervical_mucus_records[-20:]:
            html += f"        <tr><td>{date}</td><td>{cervical_mucus_zh.get(val, val)}</td></tr>\n"
        html += """      </tbody>
    </table>
  </div>
"""
    # Summary metrics
    html += """  <div class="chart-card">
    <h3>生殖健康摘要</h3>
"""
    html += f'    <div class="metric-row"><span class="metric-label">月經流量紀錄</span><span class="metric-value">{len(menstrual_flow_records)} 筆</span></div>\n'
    html += f'    <div class="metric-row"><span class="metric-label">排卵檢測紀錄</span><span class="metric-value">{len(ovulation_test_records)} 筆</span></div>\n'
    html += f'    <div class="metric-row"><span class="metric-label">性行為紀錄</span><span class="metric-value">{len(sexual_activity_records)} 筆</span></div>\n'
    html += f'    <div class="metric-row"><span class="metric-label">經間期出血紀錄</span><span class="metric-value">{len(intermenstrual_bleeding_records)} 筆</span></div>\n'
    html += f'    <div class="metric-row"><span class="metric-label">避孕紀錄</span><span class="metric-value">{len(contraceptive_records)} 筆</span></div>\n'
    html += """  </div>
</div>
"""

# ===== NEW: Water Sports / Diving Section =====
if has_diving:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#127754;</span> 水上運動 / 潛水</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>水下深度趨勢</h3>
      <p class="chart-desc">Apple Watch Ultra 記錄的潛水深度（公尺）。追蹤潛水深度有助於了解潛水習慣與安全。</p>
      <div class="chart-container"><canvas id="depthChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>水溫趨勢</h3>
      <p class="chart-desc">潛水或水上活動時的水溫（°C）。水溫影響體溫調節與潛水安全，過低的水溫需要注意失溫風險。</p>
      <div class="chart-container"><canvas id="waterTempChart"></canvas></div>
    </div>
  </div>
</div>
"""

# ===== NEW: Snow Sports Section =====
if has_snow_sports:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#9924;</span> 雪上運動</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>滑雪距離趨勢</h3>
      <p class="chart-desc">下坡滑雪的每日距離（公里），按月平均。</p>
      <div class="chart-container"><canvas id="snowDistChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>越野滑雪速度趨勢</h3>
      <p class="chart-desc">越野滑雪的平均速度（公里/小時）。越野滑雪是消耗熱量最高的運動之一。</p>
      <div class="chart-container"><canvas id="xcSkiChart"></canvas></div>
    </div>
  </div>
</div>
"""

# ===== NEW: Other Clinical Section =====
if has_clinical_other:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#128137;</span> 其他臨床指標</div>
"""
    if monthly_eda:
        html += """  <div class="chart-card">
    <h3>皮膚電導活動 (EDA)</h3>
    <p class="chart-desc">皮膚電導率（微西門子）反映交感神經系統的活動水平，與壓力反應和情緒變化相關。數值越高通常代表壓力或情緒激動越強。</p>
    <div class="chart-container"><canvas id="edaChart"></canvas></div>
  </div>
"""
    if blood_alcohol_records:
        html += """  <div class="chart-card">
    <h3>血液酒精濃度紀錄</h3>
    <p class="chart-desc">血液中的酒精濃度百分比。台灣法定標準：吐氣酒精濃度 ≥0.15 mg/L（約 BAC 0.03%）即處行政罰，≥0.25 mg/L（約 BAC 0.05%）觸犯公共危險罪。</p>
    <div class="chart-container"><canvas id="bacChart"></canvas></div>
  </div>
"""
    if inhaler_usage_count:
        html += """  <div class="chart-card">
    <h3>吸入器使用次數</h3>
    <p class="chart-desc">氣喘吸入器的使用頻率。使用頻率增加可能代表氣喘控制不佳，建議諮詢醫師調整治療計畫。</p>
    <div class="chart-container"><canvas id="inhalerChart"></canvas></div>
  </div>
"""
    html += "</div>\n"

# ===== Additional metrics in existing sections =====
# Add fall events, move time, UV, toothbrushing, perfusion, sleeping resp rate to existing sections
_extra_metrics_html = ""
if fall_events:
    _extra_metrics_html += f"""<div class="alert-box info">Apple Watch 共記錄到 <b>{len(fall_events)}</b> 次跌倒偵測事件。</div>\n"""
if daily_move_time:
    _extra_metrics_html += ""  # move_time is shown via chart in Activity
if daily_uv_exposure:
    _extra_metrics_html += ""  # UV shown via chart
if toothbrushing_count:
    _extra_metrics_html += ""  # shown via chart
if monthly_perfusion_index:
    _extra_metrics_html += ""  # shown via chart

# Build extra metrics section if anything exists
_has_extra = (fall_events or daily_move_time or daily_uv_exposure or monthly_perfusion_index or monthly_sleeping_resp_rate)
if _has_extra:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#128200;</span> 額外健康指標</div>
"""
    if fall_events:
        html += f"""  <div class="alert-box info">Apple Watch 共記錄到 <b>{len(fall_events)}</b> 次跌倒偵測事件。頻繁跌倒可能反映平衡問題或環境危險因素，建議留意。</div>
"""
    if daily_move_time:
        html += """  <div class="chart-card">
    <h3>每日活動時間（月平均）</h3>
    <p class="chart-desc">Apple Watch 偵測的活動時間（分鐘），與運動分鐘不同，活動時間包含較低強度的移動。</p>
    <div class="chart-container"><canvas id="moveTimeChart"></canvas></div>
  </div>
"""
    if daily_uv_exposure:
        html += """  <div class="chart-card">
    <h3>每日紫外線曝曬量（月平均）</h3>
    <p class="chart-desc">紫外線指數（UV Index）。指數 3-5 為中等，6-7 為高，8+ 為極高。長時間暴露在高紫外線環境下應使用防曬。</p>
    <div class="chart-container"><canvas id="uvChart"></canvas></div>
  </div>
"""
    if monthly_perfusion_index:
        html += """  <div class="chart-card">
    <h3>周邊灌注指數</h3>
    <p class="chart-desc">脈搏血氧計測量的周邊灌注指數（%），反映末梢組織的血液灌注狀況。數值過低可能代表末梢循環不良。</p>
    <div class="chart-container"><canvas id="perfusionChart"></canvas></div>
  </div>
"""
    if monthly_sleeping_resp_rate:
        html += """  <div class="chart-card">
    <h3>睡眠時呼吸速率</h3>
    <p class="chart-desc">Apple Watch 在睡眠期間測量的呼吸速率（次/分鐘）。與日間呼吸速率不同，睡眠時的呼吸速率更穩定，能更準確反映基礎呼吸功能。</p>
    <div class="chart-container"><canvas id="sleepRespChart"></canvas></div>
  </div>
"""
    if toothbrushing_count:
        html += """  <div class="chart-card">
    <h3>每月刷牙次數</h3>
    <p class="chart-desc">Apple Watch 或連線牙刷偵測到的刷牙次數。牙科醫師建議每日至少刷牙兩次，每次至少 2 分鐘。</p>
    <div class="chart-container"><canvas id="toothbrushChart"></canvas></div>
  </div>
"""
    html += "</div>\n"

# ===== NEW: Symptoms Section =====
if has_symptoms:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#128137;</span> 症狀紀錄</div>
  <div class="chart-card">
    <h3>症狀記錄總覽</h3>
    <p class="chart-desc">Apple Health 中記錄的各種症狀及出現次數。追蹤症狀的發生頻率與模式，有助於在就醫時提供更完整的資訊。</p>
    <table class="data-table">
      <thead><tr><th>症狀</th><th>記錄天數</th><th>總次數</th><th>最早日期</th><th>最近日期</th></tr></thead>
      <tbody>
"""
    for stype, zh_name in SYMPTOM_TYPES.items():
        if stype in symptom_counts and symptom_counts[stype]:
            days_data = symptom_counts[stype]
            total = sum(days_data.values())
            sorted_dates = sorted(days_data.keys())
            html += f"        <tr><td>{zh_name}</td><td>{len(days_data)}</td><td>{total}</td><td>{sorted_dates[0]}</td><td>{sorted_dates[-1]}</td></tr>\n"
    html += """      </tbody>
    </table>
  </div>
</div>
"""

# ===== NEW: Other Sports Section =====
if has_other_sports:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#127938;</span> 其他運動</div>
  <div class="two-col">
"""
    if daily_paddle_distance:
        html += """    <div class="chart-card">
      <h3>槳板運動距離（月平均）</h3>
      <p class="chart-desc">划船板、獨木舟等槳板運動的每日距離（公里）。</p>
      <div class="chart-container"><canvas id="paddleDistChart"></canvas></div>
    </div>
"""
    if daily_rowing_distance:
        html += """    <div class="chart-card">
      <h3>划船距離（月平均）</h3>
      <p class="chart-desc">划船運動的每日距離（公里）。划船是優秀的全身有氧運動。</p>
      <div class="chart-container"><canvas id="rowingDistChart"></canvas></div>
    </div>
"""
    if daily_skating_distance:
        html += """    <div class="chart-card">
      <h3>滑冰/溜冰距離（月平均）</h3>
      <p class="chart-desc">滑冰或輪滑運動的每日距離（公里）。</p>
      <div class="chart-container"><canvas id="skatingDistChart"></canvas></div>
    </div>
"""
    html += """  </div>
"""
    if monthly_paddle_speed:
        html += """  <div class="chart-card">
    <h3>槳板運動速度趨勢</h3>
    <div class="chart-container"><canvas id="paddleSpeedChart"></canvas></div>
  </div>
"""
    if monthly_rowing_speed:
        html += """  <div class="chart-card">
    <h3>划船速度趨勢</h3>
    <div class="chart-container"><canvas id="rowingSpeedChart"></canvas></div>
  </div>
"""
    html += "</div>\n"

# ===== NEW: Wheelchair Section =====
if has_wheelchair:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#9855;</span> 輪椅活動</div>
  <div class="two-col">
    <div class="chart-card">
      <h3>每日輪椅距離（月平均）</h3>
      <p class="chart-desc">使用輪椅移動的每日距離（公里）。</p>
      <div class="chart-container"><canvas id="wheelchairDistChart"></canvas></div>
    </div>
    <div class="chart-card">
      <h3>每日推動次數（月平均）</h3>
      <p class="chart-desc">每日輪椅推動次數，類似步數追蹤的輪椅對應指標。</p>
      <div class="chart-container"><canvas id="pushCountChart"></canvas></div>
    </div>
  </div>
</div>
"""

# ===== NEW: Insulin & Alcohol in Clinical =====
if insulin_delivery_records:
    html += """<div class="section">
  <div class="section-title"><span class="icon">&#128137;</span> 胰島素紀錄</div>
  <div class="chart-card">
    <h3>胰島素輸送紀錄</h3>
    <p class="chart-desc">胰島素幫浦或注射記錄的胰島素劑量（國際單位）。</p>
    <table class="data-table">
      <thead><tr><th>日期</th><th>劑量 (IU)</th></tr></thead>
      <tbody>
"""
    for date, val in insulin_delivery_records[-30:]:
        html += f"        <tr><td>{date}</td><td>{round(val, 2)}</td></tr>\n"
    html += """      </tbody>
    </table>
"""
    if len(insulin_delivery_records) > 30:
        html += f'    <p style="font-size:0.8rem; color:var(--text-secondary)">顯示最近 30 筆，共 {len(insulin_delivery_records)} 筆紀錄</p>\n'
    html += """  </div>
</div>
"""

# Update additional reproductive info in the reproductive section
if has_reproductive:
    _repro_extra = ""
    if hypertension_events:
        _repro_extra += f'<div class="metric-row"><span class="metric-label">高血壓事件</span><span class="metric-value">{len(hypertension_events)} 次</span></div>\n'
    if pregnancy_records:
        _repro_extra += f'<div class="metric-row"><span class="metric-label">懷孕紀錄</span><span class="metric-value">{len(pregnancy_records)} 筆</span></div>\n'
    if lactation_records:
        _repro_extra += f'<div class="metric-row"><span class="metric-label">哺乳紀錄</span><span class="metric-value">{len(lactation_records)} 筆</span></div>\n'
    if infrequent_menstrual_records:
        _repro_extra += f'<div class="metric-row"><span class="metric-label">月經過少事件</span><span class="metric-value">{len(infrequent_menstrual_records)} 次</span></div>\n'
    if irregular_menstrual_records:
        _repro_extra += f'<div class="metric-row"><span class="metric-label">月經不規則事件</span><span class="metric-value">{len(irregular_menstrual_records)} 次</span></div>\n'
    if prolonged_menstrual_records:
        _repro_extra += f'<div class="metric-row"><span class="metric-label">經期過長事件</span><span class="metric-value">{len(prolonged_menstrual_records)} 次</span></div>\n'
    if persistent_intermenstrual_records:
        _repro_extra += f'<div class="metric-row"><span class="metric-label">持續經間期出血</span><span class="metric-value">{len(persistent_intermenstrual_records)} 次</span></div>\n'
    if _repro_extra:
        html += f"""<div class="section">
  <div class="chart-card">
    <h3>生殖健康額外紀錄</h3>
{_repro_extra}  </div>
</div>
"""

# Show walking steadiness events and hypertension if not in reproductive section
if walking_steadiness_events and not has_reproductive:
    html += f"""<div class="alert-box info">Apple Watch 共偵測到 <b>{len(walking_steadiness_events)}</b> 次步行穩定性警示事件。</div>\n"""
if hypertension_events and not has_reproductive:
    html += f"""<div class="alert-box danger">Apple Watch 共偵測到 <b>{len(hypertension_events)}</b> 次高血壓事件。建議定期追蹤血壓。</div>\n"""

# Update personal info display if we have new characteristics
_extra_personal = ""
if personal_info.get('skin_type'):
    _extra_personal += f" &nbsp;|&nbsp; 膚質分類：{personal_info['skin_type']}"
if personal_info.get('wheelchair'):
    _extra_personal += f" &nbsp;|&nbsp; 輪椅使用：{personal_info['wheelchair']}"

html += """
<!-- ===== Disclaimer ===== -->
<div class="disclaimer">
  <strong>免責聲明：</strong>本報告僅基於 Apple Health 匯出資料進行統計分析，不構成醫療建議。所有健康數據僅供參考，
  如有任何健康疑慮或異常指標，請諮詢合格的醫療專業人員。Apple Watch 及 iPhone 所測量之數據可能存在誤差，
  不應作為臨床診斷依據。
</div>

</div><!-- end container -->

<div class="footer">
  <p>本報告由 Apple Health 資料自動產生 &nbsp;|&nbsp; 資料期間：""" + f"""{data_start_precise} 至 {data_end_precise}</p>
  <p>記錄總數：{record_count:,} 筆 &nbsp;|&nbsp; 體能訓練：{total_workout_count} 次 &nbsp;|&nbsp; 活動紀錄：{len(activity_summaries):,} 天</p>
</div>

<script>
Chart.defaults.font.family = "-apple-system, BlinkMacSystemFont, 'Noto Sans TC', sans-serif";
Chart.defaults.font.size = 11;
Chart.defaults.plugins.legend.display = true;
Chart.defaults.plugins.legend.position = 'top';
Chart.defaults.elements.point.radius = 1.5;
Chart.defaults.elements.line.tension = 0.3;
Chart.defaults.elements.line.borderWidth = 2;

const CO = {{ responsive:true, maintainAspectRatio:false, scales:{{ x:{{ ticks:{{ maxRotation:45, autoSkip:true, maxTicksLimit:18 }} }} }}, plugins:{{ legend:{{ labels:{{ boxWidth:12 }} }} }} }};
const NL = {{ ...CO, plugins:{{ ...CO.plugins, legend:{{ display:false }} }} }};
function LD(l,d,c,f=false) {{ return {{ label:l, data:d, borderColor:c, backgroundColor:f?c+'30':c, fill:f, spanGaps:true, pointRadius:1.5 }}; }}
function SL(l,d,c) {{ return {{ label:l, data:d, borderColor:c+'50', borderDash:[5,5], borderWidth:1, pointRadius:0, fill:false }}; }}

// All chart data for all granularities
const D = {multi_gran_json};
// Static timeline data (not affected by granularity)
const STATIC = {{
  vo2: {{ labels:{vo2_labels}, values:{vo2_values} }},
  weight: {{ labels:{bm_labels}, values:{bm_values} }},
  steadiness: {{ labels:{ws_labels}, values:{ws_values} }},
  hrRecovery: {{ labels:{hrr_labels}, values:{hrr_values} }},
  sixMin: {{ labels:{smw_labels}, values:{smw_values} }},
  sleepGoal: {sleep_duration_goal},
  ringMonths: {json.dumps(ring_months)},
  ringMove: {ring_move_rates},
  ringExercise: {ring_exercise_rates},
  ringStand: {ring_stand_rates},
  sleepStageMonths: {json.dumps(sleep_months_with_stages)},
  sleepCore: {sleep_core_vals},
  sleepDeep: {sleep_deep_vals},
  sleepRem: {sleep_rem_vals},
  sleepAwake: {sleep_awake_vals},
  wkMonths: {json.dumps(wk_months)},
  wkCounts: {wk_counts},
  standHourLabels: {stand_hour_labels},
  standHourRates: {stand_hour_rates},
  // New static timelines
  bodyFat: {{ labels:{bf_labels}, values:{bf_values} }},
  leanBodyMass: {{ labels:{lbm_labels}, values:{lbm_values} }},
  bodyTemp: {{ labels:{bt_labels}, values:{bt_values} }},
  cyclingFTP: {{ labels:{cftp_labels}, values:{cftp_values} }},
  bloodAlcohol: {{ labels:{bac_labels}, values:{bac_values} }},
}};

let charts = {{}};
function destroyAll() {{ Object.values(charts).forEach(c => c.destroy()); charts = {{}}; }}

function buildAllCharts(g) {{
  destroyAll();
  const d = D[g];
  function mk(id, type, data, opts) {{
    const el = document.getElementById(id);
    if (el) charts[id] = new Chart(el, {{ type, data, options: opts || CO }});
  }}

  // --- Heart ---
  mk('rhrChart','line',{{ labels:d.resting_hr[0], datasets:[LD('靜息心率 (bpm)',d.resting_hr[1],'#e74c3c')] }});
  mk('hrvChart','line',{{ labels:d.hrv[0], datasets:[LD('HRV SDNN (ms)',d.hrv[1],'#9b59b6')] }});
  mk('vo2Chart','line',{{ labels:STATIC.vo2.labels, datasets:[LD('VO₂ Max (mL/min·kg)',STATIC.vo2.values,'#1a73e8')] }});
  mk('hrrChart','line',{{ labels:STATIC.hrRecovery.labels, datasets:[LD('1分鐘心率恢復 (bpm)',STATIC.hrRecovery.values,'#2ecc71')] }});
  mk('hrOverviewChart','line',{{ labels:d.hr[0], datasets:[LD('平均',d.hr[1],'#e74c3c'),LD('最低',d.hr_min[1],'#3498db'),LD('最高',d.hr_max[1],'#e67e22')] }});

  // --- Activity ---
  mk('stepsChart','bar',{{ labels:d.steps[0], datasets:[{{ label:'平均步數',data:d.steps[1],backgroundColor:'#1a73e840',borderColor:'#1a73e8',borderWidth:1 }}] }},NL);
  mk('distanceChart','bar',{{ labels:d.distance[0], datasets:[{{ label:'平均距離 (km)',data:d.distance[1],backgroundColor:'#00968840',borderColor:'#009688',borderWidth:1 }}] }},NL);
  mk('exerciseChart','bar',{{ labels:d.exercise[0], datasets:[{{ label:'運動分鐘數',data:d.exercise[1],backgroundColor:'#2ecc7140',borderColor:'#2ecc71',borderWidth:1 }}] }},NL);
  mk('workoutCountChart','bar',{{ labels:STATIC.wkMonths, datasets:[{{ label:'訓練次數',data:STATIC.wkCounts,backgroundColor:'#e67e2240',borderColor:'#e67e22',borderWidth:1 }}] }},NL);
  mk('effortChart','bar',{{ labels:d.physical_effort[0], datasets:[{{ label:'體力消耗指數',data:d.physical_effort[1],backgroundColor:'#ff572240',borderColor:'#ff5722',borderWidth:1 }}] }},NL);
  mk('cyclingDistChart','bar',{{ labels:d.cycling_dist_sum[0], datasets:[{{ label:'自行車距離 (km)',data:d.cycling_dist_sum[1],backgroundColor:'#00968840',borderColor:'#009688',borderWidth:1 }}] }},NL);
  mk('flightsChart','bar',{{ labels:d.flights[0], datasets:[{{ label:'爬樓層數',data:d.flights[1],backgroundColor:'#e6722240',borderColor:'#e67e22',borderWidth:1 }}] }},NL);
  mk('basalEnergyChart','bar',{{ labels:d.basal_energy[0], datasets:[{{ label:'基礎代謝 (Cal)',data:d.basal_energy[1],backgroundColor:'#e91e6340',borderColor:'#e91e63',borderWidth:1 }}] }},NL);
  mk('activeEnergyChart','bar',{{ labels:d.active_energy[0], datasets:[{{ label:'活動消耗 (Cal)',data:d.active_energy[1],backgroundColor:'#e74c3c40',borderColor:'#e74c3c',borderWidth:1 }}] }},NL);
  mk('standTimeChart','bar',{{ labels:d.stand_time[0], datasets:[{{ label:'站立時間 (分鐘)',data:d.stand_time[1],backgroundColor:'#3498db40',borderColor:'#3498db',borderWidth:1 }}] }},NL);

  // --- Rings ---
  mk('ringChart','line',{{ labels:STATIC.ringMonths, datasets:[LD('活動',STATIC.ringMove,'#e74c3c'),LD('運動',STATIC.ringExercise,'#2ecc71'),LD('站立',STATIC.ringStand,'#3498db')] }},
    {{ ...CO, scales:{{ ...CO.scales, y:{{ min:0,max:100,ticks:{{ callback:v=>v+'%' }} }} }} }});

  // --- Sleep ---
  const sleepLabels = d.hr[0]; // Use same granularity labels for sleep
  // Sleep duration uses the rebucketed data we have
  const slD = d.wrist_temp[0]; // Actually we need sleep data separately - use static for stages
  mk('sleepDurationChart','line',{{ labels:d.sleep_total[0], datasets:[
    LD('平均睡眠時長 (小時)',d.sleep_total[1],'#5c6bc0',true),
    SL('目標 ('+STATIC.sleepGoal+'hr)', Array(d.sleep_total[0].length).fill(STATIC.sleepGoal), '#e74c3c')
  ] }});
  // Sleep stages (static - not rebucketed)
  mk('sleepStagesChart','bar',{{ labels:STATIC.sleepStageMonths, datasets:[
    {{ label:'核心睡眠',data:STATIC.sleepCore,backgroundColor:'#5c6bc0' }},
    {{ label:'深層睡眠',data:STATIC.sleepDeep,backgroundColor:'#283593' }},
    {{ label:'REM 睡眠',data:STATIC.sleepRem,backgroundColor:'#7986cb' }},
    {{ label:'清醒',data:STATIC.sleepAwake,backgroundColor:'#c5cae9' }}
  ] }}, {{ ...CO, scales:{{ x:{{ stacked:true,ticks:{{ maxRotation:45,autoSkip:true,maxTicksLimit:18 }} }}, y:{{ stacked:true }} }} }});
  mk('wristTempChart','line',{{ labels:d.wrist_temp[0], datasets:[LD('手腕溫度 (°C)',d.wrist_temp[1],'#e67e22')] }});
  mk('breathDistChart','line',{{ labels:d.breath_dist[0], datasets:[LD('呼吸中斷次數',d.breath_dist[1],'#e91e63')] }});

  // --- Respiratory ---
  mk('spo2Chart','line',{{ labels:d.spo2[0], datasets:[LD('SpO₂ (%)',d.spo2[1],'#1a73e8')] }},{{ ...CO, scales:{{ ...CO.scales, y:{{ min:90,max:100 }} }} }});
  mk('respChart','line',{{ labels:d.resp_rate[0], datasets:[LD('呼吸速率 (次/分)',d.resp_rate[1],'#26a69a')] }});

  // --- Body ---
  mk('weightChart','line',{{ labels:STATIC.weight.labels, datasets:[LD('體重 (kg)',STATIC.weight.values,'#e67e22')] }});

  // --- Mobility ---
  mk('steadinessChart','line',{{ labels:STATIC.steadiness.labels, datasets:[LD('步行穩定性 (%)',STATIC.steadiness.values,'#2ecc71')] }});
  mk('sixMinChart','line',{{ labels:STATIC.sixMin.labels, datasets:[LD('六分鐘步行距離 (m)',STATIC.sixMin.values,'#1a73e8')] }});
  mk('walkSpeedChart','line',{{ labels:d.walking_speed[0], datasets:[LD('步行速度 (km/hr)',d.walking_speed[1],'#3498db')] }});
  mk('stepLengthChart','line',{{ labels:d.step_length[0], datasets:[LD('步幅 (cm)',d.step_length[1],'#9b59b6')] }});
  mk('asymmetryChart','line',{{ labels:d.walking_asymmetry[0], datasets:[LD('步行不對稱性 (%)',d.walking_asymmetry[1],'#e67e22')] }});
  mk('doubleSupportChart','line',{{ labels:d.double_support[0], datasets:[LD('雙腳支撐比例 (%)',d.double_support[1],'#3498db')] }});
  mk('stairAscentChart','line',{{ labels:d.stair_ascent[0], datasets:[LD('上樓速度 (m/s)',d.stair_ascent[1],'#2ecc71')] }});
  mk('stairDescentChart','line',{{ labels:d.stair_descent[0], datasets:[LD('下樓速度 (m/s)',d.stair_descent[1],'#9b59b6')] }});
  mk('walkHRChart','line',{{ labels:d.walking_hr_avg[0], datasets:[LD('步行心率 (bpm)',d.walking_hr_avg[1],'#e74c3c')] }});

  // --- Running ---
  mk('runSpeedChart','line',{{ labels:d.running_speed[0], datasets:[LD('跑步速度 (km/hr)',d.running_speed[1],'#1a73e8')] }});
  mk('runPowerChart','line',{{ labels:d.running_power[0], datasets:[LD('跑步功率 (W)',d.running_power[1],'#e67e22')] }});
  mk('runStrideChart','line',{{ labels:d.running_stride[0], datasets:[LD('跑步步幅 (cm)',d.running_stride[1],'#2ecc71')] }});
  mk('groundContactChart','line',{{ labels:d.running_ground_contact[0], datasets:[LD('觸地時間 (ms)',d.running_ground_contact[1],'#9b59b6')] }});
  mk('oscillationChart','line',{{ labels:d.running_oscillation[0], datasets:[LD('垂直振幅 (cm)',d.running_oscillation[1],'#e91e63')] }});

  // --- Lifestyle ---
  mk('mindfulChart','bar',{{ labels:d.mindful[0], datasets:[{{ label:'正念分鐘數',data:d.mindful[1],backgroundColor:'#9b59b640',borderColor:'#9b59b6',borderWidth:1 }}] }},NL);
  mk('daylightChart','bar',{{ labels:d.daylight[0], datasets:[{{ label:'日光時間 (分鐘)',data:d.daylight[1],backgroundColor:'#f39c1240',borderColor:'#f39c12',borderWidth:1 }}] }},NL);
  mk('audioChart','line',{{ labels:d.audio_exposure[0], datasets:[LD('環境音量 (dB)',d.audio_exposure[1],'#e67e22'),SL('安全上限 (80 dB)',Array(d.audio_exposure[0].length).fill(80),'#e74c3c')] }});
  mk('headphoneChart','line',{{ labels:d.headphone_exposure[0], datasets:[LD('耳機音量 (dB)',d.headphone_exposure[1],'#e91e63'),SL('安全上限 (80 dB)',Array(d.headphone_exposure[0].length).fill(80),'#e74c3c')] }});
  mk('handwashChart','bar',{{ labels:d.handwash[0], datasets:[{{ label:'洗手次數',data:d.handwash[1],backgroundColor:'#26a69a40',borderColor:'#26a69a',borderWidth:1 }}] }},NL);
  mk('soundReductionChart','line',{{ labels:d.sound_reduction[0], datasets:[LD('降噪量 (dBASPL)',d.sound_reduction[1],'#795548')] }});
  mk('audioEventsChart','bar',{{ labels:d.audio_events[0], datasets:[{{ label:'超標事件次數',data:d.audio_events[1],backgroundColor:'#ff572240',borderColor:'#ff5722',borderWidth:1 }}] }},NL);

  // --- Stand Hour Distribution (static) ---
  mk('standHourChart','bar',{{ labels:STATIC.standHourLabels, datasets:[{{ label:'站立率 (%)',data:STATIC.standHourRates,backgroundColor:STATIC.standHourRates.map(v=>v>=50?'#2ecc7160':'#e74c3c40'),borderColor:STATIC.standHourRates.map(v=>v>=50?'#2ecc71':'#e74c3c'),borderWidth:1 }}] }},{{ ...NL, scales:{{ ...NL.scales, y:{{ min:0,max:100,ticks:{{ callback:v=>v+'%' }} }} }} }});

  // --- NEW: Body Composition ---
  mk('bodyFatChart','line',{{ labels:STATIC.bodyFat.labels, datasets:[LD('體脂率 (%)',STATIC.bodyFat.values,'#e67e22')] }});
  mk('leanMassChart','line',{{ labels:STATIC.leanBodyMass.labels, datasets:[LD('淨體重 (kg)',STATIC.leanBodyMass.values,'#2ecc71')] }});
  mk('bodyTempChart','line',{{ labels:STATIC.bodyTemp.labels, datasets:[LD('體溫 (°C)',STATIC.bodyTemp.values,'#e74c3c')] }});

  // --- NEW: Cardiac (AFib) ---
  mk('afibChart','line',{{ labels:d.afib_burden[0], datasets:[LD('AFib 負擔 (%)',d.afib_burden[1],'#e74c3c',true)] }});

  // --- NEW: Swimming ---
  mk('swimDistChart','bar',{{ labels:d.swimming_distance[0], datasets:[{{ label:'游泳距離 (m)',data:d.swimming_distance[1],backgroundColor:'#3498db40',borderColor:'#3498db',borderWidth:1 }}] }},NL);
  mk('swimStrokesChart','bar',{{ labels:d.swimming_strokes[0], datasets:[{{ label:'划水次數',data:d.swimming_strokes[1],backgroundColor:'#1a73e840',borderColor:'#1a73e8',borderWidth:1 }}] }},NL);

  // --- NEW: Cycling Advanced ---
  mk('cycleSpeedChart','line',{{ labels:d.cycling_speed[0], datasets:[LD('自行車速度 (km/hr)',d.cycling_speed[1],'#1a73e8')] }});
  mk('cyclePowerChart','line',{{ labels:d.cycling_power[0], datasets:[LD('自行車功率 (W)',d.cycling_power[1],'#e67e22')] }});
  mk('cycleCadenceChart','line',{{ labels:d.cycling_cadence[0], datasets:[LD('踏頻 (RPM)',d.cycling_cadence[1],'#2ecc71')] }});
  mk('ftpChart','line',{{ labels:STATIC.cyclingFTP.labels, datasets:[LD('FTP (W)',STATIC.cyclingFTP.values,'#e91e63')] }});

  // --- NEW: Nutrition ---
  mk('dietEnergyChart','bar',{{ labels:d.dietary_energy[0], datasets:[{{ label:'攝取熱量 (Cal)',data:d.dietary_energy[1],backgroundColor:'#e67e2240',borderColor:'#e67e22',borderWidth:1 }}] }},NL);
  mk('dietWaterChart','bar',{{ labels:d.dietary_water[0], datasets:[{{ label:'飲水量 (mL)',data:d.dietary_water[1],backgroundColor:'#3498db40',borderColor:'#3498db',borderWidth:1 }}] }},NL);
  mk('macroChart','bar',{{ labels:d.dietary_protein[0], datasets:[
    {{ label:'蛋白質 (g)',data:d.dietary_protein[1],backgroundColor:'#e74c3c80',borderColor:'#e74c3c',borderWidth:1 }},
    {{ label:'碳水化合物 (g)',data:d.dietary_carbs[1],backgroundColor:'#f39c1280',borderColor:'#f39c12',borderWidth:1 }},
    {{ label:'脂肪 (g)',data:d.dietary_fat[1],backgroundColor:'#2ecc7180',borderColor:'#2ecc71',borderWidth:1 }}
  ] }},CO);

  // --- NEW: Pulmonary ---
  mk('fev1Chart','line',{{ labels:d.fev1[0], datasets:[LD('FEV1 (L)',d.fev1[1],'#1a73e8')] }});
  mk('fvcChart','line',{{ labels:d.fvc[0], datasets:[LD('FVC (L)',d.fvc[1],'#2ecc71')] }});
  mk('pefChart','line',{{ labels:d.pef[0], datasets:[LD('PEF (L/min)',d.pef[1],'#e67e22')] }});

  // --- NEW: Reproductive ---
  mk('bbtChart','line',{{ labels:d.basal_body_temp[0], datasets:[LD('基礎體溫 (°C)',d.basal_body_temp[1],'#e91e63')] }});

  // --- NEW: Water Sports ---
  mk('depthChart','line',{{ labels:d.underwater_depth[0], datasets:[LD('水下深度 (m)',d.underwater_depth[1],'#1a73e8')] }});
  mk('waterTempChart','line',{{ labels:d.water_temp[0], datasets:[LD('水溫 (°C)',d.water_temp[1],'#3498db')] }});

  // --- NEW: Snow Sports ---
  mk('snowDistChart','bar',{{ labels:d.snow_sports_distance[0], datasets:[{{ label:'滑雪距離 (km)',data:d.snow_sports_distance[1],backgroundColor:'#5c6bc040',borderColor:'#5c6bc0',borderWidth:1 }}] }},NL);
  mk('xcSkiChart','line',{{ labels:d.xc_skiing_speed[0], datasets:[LD('越野滑雪速度 (km/hr)',d.xc_skiing_speed[1],'#9b59b6')] }});

  // --- NEW: Other Clinical ---
  mk('edaChart','line',{{ labels:d.eda[0], datasets:[LD('EDA (μS)',d.eda[1],'#9b59b6')] }});
  mk('bacChart','line',{{ labels:STATIC.bloodAlcohol.labels, datasets:[LD('血液酒精 (%)',STATIC.bloodAlcohol.values,'#e74c3c')] }});
  mk('inhalerChart','bar',{{ labels:d.inhaler[0], datasets:[{{ label:'吸入器使用次數',data:d.inhaler[1],backgroundColor:'#26a69a40',borderColor:'#26a69a',borderWidth:1 }}] }},NL);

  // --- NEW: Extra metrics ---
  mk('moveTimeChart','bar',{{ labels:d.move_time[0], datasets:[{{ label:'活動時間 (分鐘)',data:d.move_time[1],backgroundColor:'#1a73e840',borderColor:'#1a73e8',borderWidth:1 }}] }},NL);
  mk('uvChart','bar',{{ labels:d.uv_exposure[0], datasets:[{{ label:'UV 指數',data:d.uv_exposure[1],backgroundColor:'#f39c1240',borderColor:'#f39c12',borderWidth:1 }}] }},NL);
  mk('perfusionChart','line',{{ labels:d.perfusion_index[0], datasets:[LD('灌注指數 (%)',d.perfusion_index[1],'#e91e63')] }});
  mk('sleepRespChart','line',{{ labels:d.sleeping_resp_rate[0], datasets:[LD('睡眠呼吸速率 (次/分)',d.sleeping_resp_rate[1],'#5c6bc0')] }});
  mk('toothbrushChart','bar',{{ labels:d.toothbrush[0], datasets:[{{ label:'刷牙次數',data:d.toothbrush[1],backgroundColor:'#26a69a40',borderColor:'#26a69a',borderWidth:1 }}] }},NL);

  // --- NEW: Other Sports ---
  mk('paddleDistChart','bar',{{ labels:d.paddle_distance[0], datasets:[{{ label:'槳板距離 (km)',data:d.paddle_distance[1],backgroundColor:'#00968840',borderColor:'#009688',borderWidth:1 }}] }},NL);
  mk('rowingDistChart','bar',{{ labels:d.rowing_distance[0], datasets:[{{ label:'划船距離 (km)',data:d.rowing_distance[1],backgroundColor:'#3498db40',borderColor:'#3498db',borderWidth:1 }}] }},NL);
  mk('skatingDistChart','bar',{{ labels:d.skating_distance[0], datasets:[{{ label:'滑冰距離 (km)',data:d.skating_distance[1],backgroundColor:'#9b59b640',borderColor:'#9b59b6',borderWidth:1 }}] }},NL);
  mk('paddleSpeedChart','line',{{ labels:d.paddle_speed[0], datasets:[LD('槳板速度 (km/hr)',d.paddle_speed[1],'#009688')] }});
  mk('rowingSpeedChart','line',{{ labels:d.rowing_speed[0], datasets:[LD('划船速度 (km/hr)',d.rowing_speed[1],'#3498db')] }});

  // --- NEW: Wheelchair ---
  mk('wheelchairDistChart','bar',{{ labels:d.wheelchair_distance[0], datasets:[{{ label:'輪椅距離 (km)',data:d.wheelchair_distance[1],backgroundColor:'#1a73e840',borderColor:'#1a73e8',borderWidth:1 }}] }},NL);
  mk('pushCountChart','bar',{{ labels:d.push_count[0], datasets:[{{ label:'推動次數',data:d.push_count[1],backgroundColor:'#e67e2240',borderColor:'#e67e22',borderWidth:1 }}] }},NL);
}}

function switchGranularity(g) {{ buildAllCharts(g); }}
buildAllCharts('{GRANULARITY}');

// --- ECG Chart (clinical grid style) ---
(function() {{
  const el = document.getElementById('ecgChart');
  if (!el) return;
  const samples = {ecg_window_mv if ecg_data and ecg_window_mv else '[]'};
  if (!samples.length) return;
  const sampleRate = 512;
  const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches;

  // Build {{x,y}} data points for linear x-axis
  const xyData = samples.map((v, i) => ({{ x: i / sampleRate, y: v }}));

  // Clinical ECG grid background plugin
  const ecgGridPlugin = {{
    id: 'ecgGrid',
    beforeDraw(chart) {{
      const {{ ctx, chartArea: {{ left, right, top, bottom }}, scales: {{ x, y }} }} = chart;
      ctx.save();

      // Minor grid (0.04s horizontal, 0.1mV vertical)
      ctx.strokeStyle = isDark ? 'rgba(220,100,100,0.25)' : 'rgba(210,70,70,0.22)';
      ctx.lineWidth = 0.5;
      for (let t = 0; t <= 5; t += 0.04) {{
        const px = x.getPixelForValue(t);
        if (px >= left && px <= right) {{
          ctx.beginPath(); ctx.moveTo(px, top); ctx.lineTo(px, bottom); ctx.stroke();
        }}
      }}
      for (let mv = Math.ceil(y.min * 10) / 10; mv <= y.max; mv += 0.1) {{
        const py = y.getPixelForValue(mv);
        if (py >= top && py <= bottom) {{
          ctx.beginPath(); ctx.moveTo(left, py); ctx.lineTo(right, py); ctx.stroke();
        }}
      }}

      // Major grid (0.2s horizontal, 0.5mV vertical)
      ctx.strokeStyle = isDark ? 'rgba(230,90,90,0.55)' : 'rgba(200,60,60,0.45)';
      ctx.lineWidth = 1;
      for (let t = 0; t <= 5; t += 0.2) {{
        const px = x.getPixelForValue(t);
        if (px >= left && px <= right) {{
          ctx.beginPath(); ctx.moveTo(px, top); ctx.lineTo(px, bottom); ctx.stroke();
        }}
      }}
      for (let mv = Math.ceil(y.min * 2) / 2; mv <= y.max; mv += 0.5) {{
        const py = y.getPixelForValue(mv);
        if (py >= top && py <= bottom) {{
          ctx.beginPath(); ctx.moveTo(left, py); ctx.lineTo(right, py); ctx.stroke();
        }}
      }}
      ctx.restore();
    }}
  }};

  new Chart(el, {{
    type: 'scatter',
    data: {{
      datasets: [{{
        data: xyData,
        showLine: true,
        borderColor: isDark ? '#4fc3f7' : '#1a1a1a',
        borderWidth: 1.2,
        pointRadius: 0,
        tension: 0,
        fill: false,
      }}]
    }},
    options: {{
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: {{ legend: {{ display: false }}, tooltip: {{ enabled: false }} }},
      scales: {{
        x: {{
          type: 'linear',
          min: 0,
          max: 5,
          ticks: {{
            stepSize: 1,
            callback: v => v + 's',
            color: '#999'
          }},
          grid: {{ display: false }},
          title: {{ display: true, text: '時間 (秒)', color: '#999', font: {{ size: 11 }} }}
        }},
        y: {{
          ticks: {{
            stepSize: 0.1,
            color: '#999'
          }},
          grid: {{ display: false }},
          title: {{ display: true, text: 'mV', color: '#999', font: {{ size: 11 }} }}
        }}
      }}
    }},
    plugins: [ecgGridPlugin]
  }});
}})();

</script>
</body>
</html>"""

# Write report
output_path = os.path.join(os.path.dirname(__file__), 'health_report.html')
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"\nReport generated: {output_path}")
print(f"File size: {os.path.getsize(output_path) / 1024:.1f} KB")
