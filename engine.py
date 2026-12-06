"""AeroVision TT: deterministic image-space area and aerodynamic model."""
import cv2
import numpy as np


def scale_from_points(p1, p2, length_m):
    d = float(np.linalg.norm(np.asarray(p1, float)-np.asarray(p2, float)))
    if not np.isfinite(d) or d < 20 or not np.isfinite(length_m) or length_m <= 0:
        raise ValueError('Reference must be positive and span at least 20 pixels.')
    return float(length_m / d)


def segment(frame, background, threshold=25, min_component=8, close=0, roi=None):
    if frame.shape != background.shape:
        raise ValueError('Camera resolution changed; recapture background and calibrate.')
    if not 1 <= int(threshold) <= 255 or not 1 <= int(min_component) <= 10000 or close not in (0, 3, 5):
        raise ValueError('Invalid segmentation settings.')
    diff = cv2.absdiff(frame, background).max(axis=2)
    mask = (diff >= threshold).astype(np.uint8)*255
    h,w = mask.shape
    if roi is not None:
        x0,y0,x1,y1 = map(int,roi)
        if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
            raise ValueError('Invalid region of interest.')
        keep = np.zeros_like(mask); keep[y0:y1,x0:x1] = 255
        mask = cv2.bitwise_and(mask,keep)
    if close:
        mask = cv2.morphologyEx(mask,cv2.MORPH_CLOSE, np.ones((close,close),np.uint8))
        if roi is not None: mask = cv2.bitwise_and(mask,keep)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    valid = stats[:,cv2.CC_STAT_AREA] >= min_component; valid[0] = False
    mask = valid[labels].astype(np.uint8)*255
    ys,xs = np.nonzero(mask)
    clipped = bool(len(xs) and (xs.min() <= 1 or xs.max() >= w-2 or ys.min() <= 1 or ys.max() >= h-2))
    if roi is not None and len(xs):
        clipped |= bool(xs.min() <= x0+1 or xs.max() >= x1-2 or ys.min() <= y0+1 or ys.max() >= y1-2)
    return mask, int(len(xs)), clipped


def aero(area, cd, speed_kmh, rho=1.225):
    if area < 0 or cd <= 0 or speed_kmh < 0 or rho <= 0: raise ValueError('Invalid physics input.')
    cda = area*cd; v=speed_kmh/3.6
    return {'cda_m2':cda,'drag_n':0.5*rho*cda*v*v,'power_w':0.5*rho*cda*v**3}


def overlay(frame, mask):
    out = frame.copy(); fg=mask.astype(bool)
    out[fg] = (0.50*out[fg]+0.50*np.array([110,220,35])).astype(np.uint8)
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out,contours,-1,(40,245,80),1)
    return out
