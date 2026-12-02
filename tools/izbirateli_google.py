#!/usr/bin/env python3
"""Одна Google-таблица на несколько дел списков избирателей (слово автора 02.12.2026): лист записей на каждое дело
(«Участок 27» …), общие «Итоги», «Фамилии», «Находки», «Описание», «Источники» (одно дело — одна строка).
Сайт читает из неё записи (лист sheetTab) и источники (строка своего шифра); описание, итоги и фамилии — из запасной копии.
Запуск: python3 tools/izbirateli_google.py ВЫХОД.xlsx tools/izb/<key>.json [tools/izb/<key2>.json …]"""
import csv, json, os, sys
import openpyxl
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out, cfgs = sys.argv[1], [json.load(open(f, encoding='utf-8')) for f in sys.argv[2:]]
rd = lambda p: list(csv.reader(open(os.path.join(R, p), encoding='utf-8')))
wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Как пользоваться'
for line in ['Списки избирателей 1935 — индекс для сайта «Янка | Janka»',
             'Эта таблица — главная копия записей сайта. Что исправлено здесь, через несколько минут появляется на сайте.', '',
             'Листы', 'Участок N — записи одного архивного дела, как в источнике. Колонку ID не менять: по ней правки от посетителей находят нужную строку. «(?)» — неуверенное чтение.',
             'Проверено — после сверки записи со сканом поставьте «да».', 'Источники — архивные дела (одно дело — одна строка), листы, ссылка на сканы.',
             'Итоги, Фамилии, Описание — для справки; сайт берёт их из запасной копии.', '',
             'Правила', 'Не переименовывать листы и не менять заголовки колонок — сайт читает их по названиям.']:
    ws.append([line])
for c in cfgs:
    w = wb.create_sheet(c['sheetTab'])
    for r in rd(f"data/docs/{c['key']}/zhiteli.csv"): w.append(r)
for name, f in (('Итоги', 'itogi'), ('Фамилии', 'familii')):
    w = wb.create_sheet(name); head = None
    for c in cfgs:
        rows = rd(f"data/docs/{c['key']}/{f}.csv")
        if head is None: head = ['Участок'] + rows[0]; w.append(head)
        for r in rows[1:]: w.append([c['sheetTab']] + r)
w = wb.create_sheet('Находки'); w.append(['ID', 'Показывать', 'Вид', 'Дата', 'Источник', 'Ярлык RU', 'Ярлык BE', 'Ярлык EN', 'Текст RU', 'Текст BE', 'Текст EN', 'Полный текст RU', 'Полный текст BE', 'Полный текст EN'])
w = wb.create_sheet('Описание'); w.append(['Участок', 'Поле', 'RU', 'BE', 'EN'])
docs = {}
for f in sorted(os.listdir(os.path.join(R, 'data/villages'))):
    for d in json.load(open(os.path.join(R, 'data/villages', f), encoding='utf-8')).get('docs', []):
        docs.setdefault(d['key'], d)
for c in cfgs:
    d = docs[c['key']]
    for k, n in (('title', 'Название'), ('subtitle', 'Подзаголовок'), ('description', 'Описание')):
        w.append([c['sheetTab'], n, d[k]['ru'], d[k]['be'], d[k]['en']])
w = wb.create_sheet('Источники'); w.append(['Архив, шифр', 'Документ', 'Годы', 'Листы / кадры', 'Записей в индексе', 'Сканы онлайн'])
for c in cfgs:
    for s in docs[c['key']]['sources']: w.append([s['code'], s['doc'], s['years'], s['leaves'], s['records'], s['link']])
for w in wb.worksheets:
    for row in w.iter_rows():
        for x in row: x.number_format = '@'
wb.save(out); print(out)
