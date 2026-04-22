#!/usr/bin/env python3
"""生成分镜稿 Excel 文件。

Usage:
    python3 generate_storyboard.py \
        --project-dir /path/to/project \
        --video-path /path/to/video.mp4 \
        --storyboard-data '[
            {"num":1,"start":0,"end":3,"scene":"办公室","desc":"坐在电脑前","subtitle":"18:30 已经淦了一天"},
            ...
        ]'
"""

import argparse
import json
import os
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as XlImage


HEADER_FONT = Font(name="微软雅黑", bold=True, size=12, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="2E4057", end_color="2E4057", fill_type="solid")
NORMAL_FONT = Font(name="微软雅黑", size=10)
BOLD_FONT = Font(name="微软雅黑", bold=True, size=11)
WRAP_ALIGN = Alignment(wrap_text=True, vertical="top", horizontal="left")
CENTER_ALIGN = Alignment(wrap_text=True, vertical="center", horizontal="center")
THIN_BORDER = Border(
    left=Side(style="thin", color="D0D0D0"),
    right=Side(style="thin", color="D0D0D0"),
    top=Side(style="thin", color="D0D0D0"),
    bottom=Side(style="thin", color="D0D0D0"),
)
INFO_HEADER_FILL = PatternFill(start_color="E8EDF2", end_color="E8EDF2", fill_type="solid")


def create_storyboard_sheet(ws, storyboard, frames_dir):
    """创建分镜稿 sheet。"""
    headers = ["分镜", "时间", "时长(秒)", "场景", "画面描述", "字幕文案", "截图"]
    col_widths = [8, 14, 10, 18, 45, 35, 15]

    for col, (header, width) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = CENTER_ALIGN
        cell.border = THIN_BORDER
        ws.column_dimensions[get_column_letter(col)].width = width

    for row_idx, item in enumerate(storyboard, 2):
        num = item["num"]
        start = item["start"]
        end = item["end"]
        scene = item["scene"]
        desc = item["desc"]
        subtitle = item["subtitle"]
        duration = end - start

        values = [
            (1, num, BOLD_FONT, CENTER_ALIGN),
            (2, f"{start}s - {end}s", NORMAL_FONT, CENTER_ALIGN),
            (3, duration, NORMAL_FONT, CENTER_ALIGN),
            (4, scene, NORMAL_FONT, WRAP_ALIGN),
            (5, desc, NORMAL_FONT, WRAP_ALIGN),
            (6, subtitle, NORMAL_FONT, WRAP_ALIGN),
        ]

        for col, val, font, align in values:
            cell = ws.cell(row=row_idx, column=col, value=val)
            cell.font = font
            cell.alignment = align
            cell.border = THIN_BORDER

        # 插入截图（取分镜中间帧）
        mid_time = (start + end) // 2
        frame_path = os.path.join(frames_dir, f"frame_{mid_time}s.jpg")
        cell = ws.cell(row=row_idx, column=7)
        cell.alignment = CENTER_ALIGN
        cell.border = THIN_BORDER

        if os.path.exists(frame_path):
            img = XlImage(frame_path)
            img.width = 120
            img.height = 213  # 9:16
            ws.add_image(img, f"G{row_idx}")

        ws.row_dimensions[row_idx].height = 130

    ws.row_dimensions[1].height = 25


def create_info_sheet(ws, info):
    """创建视频信息 sheet。"""
    for row_idx, (key, value) in enumerate(info, 1):
        cell_key = ws.cell(row=row_idx, column=1, value=key)
        cell_key.font = BOLD_FONT
        cell_key.fill = INFO_HEADER_FILL
        cell_key.border = THIN_BORDER

        cell_val = ws.cell(row=row_idx, column=2, value=value)
        cell_val.font = NORMAL_FONT
        cell_val.alignment = WRAP_ALIGN
        cell_val.border = THIN_BORDER

    ws.column_dimensions["A"].width = 15
    ws.column_dimensions["B"].width = 80


def create_structure_sheet(ws, structure):
    """创建结构分析 sheet。"""
    headers = ["阶段", "时间范围", "时长", "占比", "情绪"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = CENTER_ALIGN
        cell.border = THIN_BORDER

    for row_idx, row_data in enumerate(structure, 2):
        for col, val in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col, value=val)
            cell.font = NORMAL_FONT
            cell.alignment = CENTER_ALIGN
            cell.border = THIN_BORDER

    ws.column_dimensions["A"].width = 15
    ws.column_dimensions["B"].width = 15
    ws.column_dimensions["C"].width = 10
    ws.column_dimensions["D"].width = 10
    ws.column_dimensions["E"].width = 18


def main():
    parser = argparse.ArgumentParser(description="生成分镜稿 Excel")
    parser.add_argument("--project-dir", required=True, help="项目文件夹路径")
    parser.add_argument("--video-path", required=True, help="视频文件路径")
    parser.add_argument("--storyboard-data", required=True, help="分镜 JSON 数据")
    parser.add_argument("--info", default="{}", help="视频信息 JSON")
    parser.add_argument("--structure", default="[]", help="结构分析 JSON")
    args = parser.parse_args()

    storyboard = json.loads(args.storyboard_data)
    info = json.loads(args.info)
    structure = json.loads(args.structure)

    frames_dir = os.path.join(args.project_dir, "frames")
    output_path = os.path.join(args.project_dir, "分镜稿.xlsx")

    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "分镜稿"
    create_storyboard_sheet(ws1, storyboard, frames_dir)

    if info:
        ws2 = wb.create_sheet("视频信息")
        create_info_sheet(ws2, info)

    if structure:
        ws3 = wb.create_sheet("结构分析")
        create_structure_sheet(ws3, structure)

    wb.save(output_path)
    size = os.path.getsize(output_path)
    # 输出 JSON 格式方便程序解析
    print(json.dumps({
        "output_path": output_path,
        "size_bytes": size,
        "size_mb": round(size / 1024 / 1024, 2),
        "storyboard_count": len(storyboard),
    }))


if __name__ == "__main__":
    main()
