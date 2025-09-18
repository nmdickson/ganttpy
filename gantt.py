import json
import datetime

import matplotlib.pyplot as plt
import matplotlib.patches as mpl_pch
from matplotlib.dates import AutoDateLocator, AutoDateFormatter

# TODO deadlines (thick vertical bars with labels, defined in the json)
# TODO add label to today

_COLORS = {'tab:blue', 'tab:orange', 'tab:green', 'tab:red', 'tab:purple',
           'tab:brown', 'tab:pink', 'tab:gray', 'tab:olive', 'tab:cyan'}


class Gantt:
    '''container for all tasks, also does the plotting'''

    @property
    def tasks(self):
        return self._tasks

    def _read(self, source):
        '''read/init the project info/tasks from a file'''
        self._rawdata = json.load(source)

        self.name = self._rawdata['name']
        self.manager = self._rawdata['manager']

        self._tasks = [Task(tsk) for tsk in self._rawdata['tasks']]

        # Compile the set of all categories represented in the tasks
        self.categories = {tsk.category for tsk in self._tasks if tsk.category}
        self._cat_clrs = dict(zip(self.categories, _COLORS))

    def _write(self, out):
        '''write any changes out to the file? if thats a thing we can do'''
        pass

    def __init__(self, source_file):
        with open(source_file, 'r') as src_json:
            self._read(src_json)

    def _plot(self, today=True):
        self._fig, self._ax = plt.subplots()
        self._fig.suptitle(self.name)

        # N = len(self.tasks)
        i = 0
        for task in self.tasks:

            colour = self._cat_clrs[task.category] if task.category else None

            task._add_bar(self._ax, i, fc=colour, ec='k')

            if task.parent:
                N_sub = len(task.subtasks)

                self._ax.vlines(task.start, ymax=i + 0.4, ymin=i - N_sub - 0.4,
                                colors='k')

                i_parent = i
                i -= 1

                for subtask in task.subtasks:

                    if subtask.start == task.start:
                        arw_kw = {'arrowstyle': "-|>"}
                        self._ax.annotate(
                            "",
                            xytext=(task.start, i),
                            xy=(subtask.start, i),
                            arrowprops=arw_kw,
                        )
                    else:
                        arw_kw = {
                            'arrowstyle': "-|>", 'fc': 'k',
                            'connectionstyle': "angle,angleA=90,angleB=0,rad=0"
                        }
                        self._ax.annotate(
                            "",
                            xytext=(task.start, i_parent),
                            xy=(subtask.start, i),
                            arrowprops=arw_kw,
                        )

                    subtask._add_bar(self._ax, i, fc=colour)
                    i -= 1
            else:
                i -= 1

        if today:
            self._ax.axvline(datetime.datetime.now(), c='r')

        self._fmt_dates()

        # make a legend entry for each category
        if self.categories:
            patches = [mpl_pch.Patch(color=clr, label=cat, alpha=0.6)
                       for cat, clr in self._cat_clrs.items()]

            self._ax.legend(handles=patches)

        self._ax.grid(axis='x')
        self._ax.set_yticks([])
        self._fig.tight_layout()

        Descriptor(self._fig, self.tasks)

    def _fmt_dates(self):
        locator = AutoDateLocator()
        formatter = AutoDateFormatter(locator)

        self._ax.xaxis.set_major_locator(locator)
        self._ax.xaxis.set_major_formatter(formatter)

        self._ax.fmt_xdata = formatter
        self._fig.autofmt_xdate()

    def show(self, *args, **kwargs):
        self._plot()
        plt.show(*args, **kwargs)


class Task:
    '''container for a task
    contains name/description, start, end, progress, category
    '''
    # dates are iso: YYYY-MM-DD[*HH[:MM[:SS[.fff[fff]]]][+HH:MM[:SS[.ffffff]]]]

    def __str__(self):
        return f'{self.name} ({self.start}->{self.end})'

    def __init__(self, source):
        '''init from a source dict with all those attributes'''

        # required fields
        self.name = source['name']
        self.start = datetime.datetime.fromisoformat(source['start'])
        self.end = datetime.datetime.fromisoformat(source['end'])
        self.duration = self.end - self.start

        if self.duration.total_seconds() < 0:
            mssg = "Start comes before end?"
            raise ValueError(mssg)

        # optional fields
        self.description = source.get('description', None)
        self.category = source.get('category', None)
        self.progress = source.get('progress', None)

        # Subtasks
        if 'subtasks' in source:
            self.parent = True
            self.subtasks = []

            for sub in source['subtasks']:

                sub.setdefault('category', self.category)

                st = Task(sub)

                # error-check that it's contained with this parent
                if st.start < self.start:
                    mssg = f"Subtask {st} starts before parent task {self}"
                    raise ValueError(mssg)

                if st.end > self.end:
                    mssg = f"Subtask {st} ends after parent task {self}"
                    raise ValueError(mssg)

                self.subtasks.append(st)

            self.subtasks.sort(key=lambda t: t.start)

        else:
            self.parent, self.subtasks = False, None

    def _add_bar(self, ax, y, fc=None, ec=None):
        '''add the bar representing this task to ax, at y.
        Does not handle subtasks, those must manually be added using their
        respective _add_bar methods
        '''
        kw = {'alpha': 0.6, 'fc': fc, 'ec': ec,
              'zorder': 10, 'joinstyle': 'round', 'picker': True}

        duration_days = self.duration.total_seconds() / (60 * 60 * 24)

        bar = ax.barh(y, duration_days, left=self.start, **kw)

        bar[0].task = self

        ax.bar_label(bar, [self.name], padding=2)

        if self.progress:

            prog_kw = {'alpha': 1, 'zorder': 10}

            perc_done = duration_days * self.progress
            ax.barh(y, perc_done, left=self.start,
                    height=0.4, fc=bar[0].get_fc(), **prog_kw)


class Descriptor:

    arrow = {'arrowstyle': "-", "connectionstyle": "arc3", "color": "black"}

    def __init__(self, fig, tasks):
        self.fig = fig

        # self.xdata, self.ydata = xdata, ydata
        # self.delx = ((np.nanmax(self.xdata) - np.nanmin(self.xdata)) / 10)
        # self.dely = ((np.nanmax(self.ydata) - np.nanmin(self.ydata)) / 10)

        self.fig.canvas.mpl_connect('pick_event', self)

        # Which tasks are currently being shown
        self.cur_shown = set()

        # self.cur_ind = None

    def __call__(self, event):

        rect = event.artist
        task = rect.task
        print(rect, rect.task)

        if task in self.cur_shown:
            print('CURENTLY SHOWN, REMOVE IT')
            self.cur_shown.remove(task)

        else:
            print('NOT YET SHOWN, ADD IT')
            self.cur_shown.add(task)

            x, y = rect.xy[0] + rect.get_width(), rect.xy[1] + rect.get_height()

            text = f'{task.name}\n{task.description}'

            props = dict(ec='k', fc='gray', alpha=0.5)
            rect.axes.text(x, y, text, fontsize=14,
                           verticalalignment='top', bbox=props, wrap=True)

        # ind = event.ind[0]
        # ax = event.artist.axes

        # xy = (self.xdata[ind], self.ydata[ind])

        # xtext = self.xdata[ind] + self.delx
        # ytext = self.ydata[ind] + self.dely

        # if ytext > np.nanmax(self.ydata):
        #     ytext = np.nanmax(self.ydata)

        # cluster = tbl["Cluster"][ind]

        # # clear old annotation
        # if self.cur_annot is not None:
        #     self.cur_annot.remove()

        # if ind == self.cur_ind:
        #     self.cur_ind = None
        #     self.cur_annot = None

        # else:
        #     self.cur_ind = ind
        #     self.cur_annot = ax.annotate(cluster, xy, (xtext, ytext),
        #                                  arrowprops=self.arrow)

        rect.axes.autoscale()
        self.fig.canvas.draw()


# TEST
if __name__ == '__main__':
    plt.style.use('seaborn')
    chart = Gantt('test.json')
    chart.show()
