# Gantt Charts, in Python

Simple utility for making gantt charts in matplotlib, based on a json file of
tasks and subtasks

## Usage

Use this in Python like:

```python
import gantt

chart = gantt.Gantt('outline.json')

chart.show()

```

where the JSON file has the general structure shown in the example `test.json`
file.
