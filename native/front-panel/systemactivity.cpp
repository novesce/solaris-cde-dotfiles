// SPDX-License-Identifier: GPL-2.0-or-later
#include <QElapsedTimer>
#include <QFile>
#include <QHash>
#include <QQmlExtensionPlugin>
#include <QTimer>
#include <qqml.h>

#include <algorithm>
#include <cstdio>
#include <dirent.h>
#include <fcntl.h>
#include <optional>
#include <string_view>
#include <unistd.h>
#include <utility>

struct Sample {
    qulonglong total = 0;
    qulonglong idle = 0;
    qint64 time = 0;
};

// Both procfs and sysfs regenerate the counters on reads from offset zero.
static bool readCounters(int fd, char (&line)[512])
{
    const auto size = pread(fd, line, sizeof(line) - 1, 0);
    if (size <= 0)
        return false;
    line[size] = '\0';
    return true;
}

static bool readCpu(QFile &file, Sample &sample)
{
    if (!file.isOpen() && !file.open(QIODevice::ReadOnly))
        return false;

    char line[512];
    if (!readCounters(file.handle(), line)) {
        file.close();
        return false;
    }

    qulonglong times[8];
    // Guest time is already included in user and nice.
    if (std::sscanf(line, "cpu %llu %llu %llu %llu %llu %llu %llu %llu",
                    &times[0], &times[1], &times[2], &times[3],
                    &times[4], &times[5], &times[6], &times[7]) != 8)
        return false;

    for (auto time : times)
        sample.total += time;
    sample.idle = times[3] + times[4];
    return true;
}

struct DiskCounter {
    qulonglong completed = 0;
    bool physical = false;
    bool seen = false;
};

static bool classifyDisk(int directory, const char *name, DiskCounter &counter)
{
    // /sys/block lists whole disks. The link prefix distinguishes virtual
    // devices without resolving the full path or walking the device tree.
    char target[64];
    const auto length = readlinkat(directory, name, target, sizeof(target));
    if (length <= 0)
        return false;
    counter.physical = std::string_view(target, length).find("/devices/virtual/block/") == std::string_view::npos;
    return true;
}

class DiskSampler
{
public:
    void reset() { counters.clear(); }

    qulonglong sample()
    {
        DIR *devices = opendir("/sys/block");
        if (!devices) {
            reset();
            return 0;
        }

        qulonglong operations = 0;
        const int directory = dirfd(devices);
        while (const auto *device = readdir(devices)) {
            if (device->d_name[0] == '.')
                continue;

            // Only classify newly attached drives. A disappeared entry or
            // failed read gets pruned below, so its next reading is a baseline.
            auto [counter, attached] = counters.tryEmplace(device->d_ino);
            if (attached && !classifyDisk(directory, device->d_name, *counter))
                continue;
            if (!counter->physical) {
                counter->seen = true;
                continue;
            }

            char name[sizeof(device->d_name) + sizeof("/stat")];
            std::snprintf(name, sizeof(name), "%s/stat", device->d_name);
            const int fd = openat(directory, name, O_RDONLY | O_CLOEXEC);
            if (fd < 0)
                continue;
            char line[512];
            const bool ok = readCounters(fd, line);
            close(fd);
            qulonglong reads, writes;
            if (!ok || std::sscanf(line, "%llu %*s %*s %*s %llu", &reads, &writes) != 2)
                continue;

            const auto count = reads + writes;
            if (!attached && count >= counter->completed)
                operations += count - counter->completed;
            counter->completed = count;
            counter->seen = true;
        }
        closedir(devices);

        counters.removeIf([](auto it) { return !std::exchange(it->seen, false); });
        return operations;
    }

private:
    QHash<ino_t, DiskCounter> counters;
};

class SystemActivity : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool running READ running WRITE setRunning NOTIFY runningChanged)
    Q_PROPERTY(bool valid READ valid NOTIFY sampleChanged)
    Q_PROPERTY(double cpuUsage READ cpuUsage NOTIFY sampleChanged)
    Q_PROPERTY(double diskOperations READ diskOperations NOTIFY sampleChanged)

public:
    explicit SystemActivity(QObject *parent = nullptr) : QObject(parent)
    {
        timer.setInterval(2000);
        connect(&timer, &QTimer::timeout, this, &SystemActivity::sample);
    }

    bool running() const { return timer.isActive(); }
    bool valid() const { return hasSample; }
    double cpuUsage() const { return cpu; }
    double diskOperations() const { return operations; }

    void setRunning(bool running)
    {
        if (running == this->running())
            return;

        if (running) {
            clock.start();
            sample();
            timer.start();
        } else {
            timer.stop();
            cpuFile.close();
            previous.reset();
            disks.reset();
            invalidate();
        }
        Q_EMIT runningChanged();
    }

Q_SIGNALS:
    void runningChanged();
    void sampleChanged();

private:
    void invalidate()
    {
        if (!hasSample)
            return;
        hasSample = false;
        Q_EMIT sampleChanged();
    }

    void sample()
    {
        Sample current;
        if (!readCpu(cpuFile, current)) {
            previous.reset();
            disks.reset();
            invalidate();
            return;
        }
        const auto completed = disks.sample();
        current.time = clock.nsecsElapsed();

        if (previous && current.total > previous->total && current.time > previous->time) {
            const auto total = current.total - previous->total;
            const auto idle = current.idle >= previous->idle ? current.idle - previous->idle : 0;
            cpu = 100.0 * (total - std::min(total, idle)) / total;

            operations = completed * 1.0e9 / (current.time - previous->time);
            hasSample = true;
            Q_EMIT sampleChanged();
        } else {
            invalidate();
        }
        previous = current;
    }

    QFile cpuFile{QStringLiteral("/proc/stat")};
    DiskSampler disks;
    QTimer timer;
    QElapsedTimer clock;
    std::optional<Sample> previous;
    bool hasSample = false;
    double cpu = 0;
    double operations = 0;
};

class ActivityPlugin : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)

    void registerTypes(const char *uri) override
    {
        qmlRegisterType<SystemActivity>(uri, 1, 0, "SystemActivity");
    }
};

#include "systemactivity.moc"
