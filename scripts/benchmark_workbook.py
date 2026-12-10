"""Populate the single-image benchmark template with measured timings."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

BENCHMARK_CONFIGS = (('sequential', 1), ('parallel', 1), ('parallel', 2), ('parallel', 4))
TEMPLATE = Path(__file__).resolve().parents[1] / 'gui' / 'benchmark_template.xlsx'
SHEET = 'xl/worksheets/sheet1.xml'
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def save_benchmark(path, image_name, filter_name, blur_size, times):
    settings = f'Blur {blur_size}×{blur_size}' if blur_size else filter_name.title()
    values = {'C5': image_name, 'E5': settings}
    serial_seconds = times.get(('sequential', 1))
    for row, config in enumerate(BENCHMARK_CONFIGS, 8):
        seconds = times.get(config)
        values[f'D{row}'] = seconds
        values[f'E{row}'] = serial_seconds / seconds if serial_seconds and seconds else ''
    write_workbook(TEMPLATE, path, values)


def write_workbook(template_path, path, values):
    with ZipFile(template_path) as template:
        sheet = ET.fromstring(template.read(SHEET))
        cells = {cell.attrib['r']: cell for cell in sheet.iter(f'{NS}c')}
        for address, value in values.items():
            cell = cells[address]
            value_node = cell.find(f'{NS}v')
            if value_node is not None:
                cell.remove(value_node)
            if value is None:
                cell.attrib.pop('t', None)
            else:
                cell.set('t', 'str' if isinstance(value, str) else 'n')
                ET.SubElement(cell, f'{NS}v').text = str(value)
        with ZipFile(path, 'x', compression=ZIP_DEFLATED) as workbook:
            for name in template.namelist():
                workbook.writestr(name, ET.tostring(sheet, encoding='utf-8') if name == SHEET else template.read(name))
