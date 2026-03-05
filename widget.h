#ifndef WIDGET_H
#define WIDGET_H

#include <QWidget>
#include <QUdpSocket>
#include <QProcess>

QT_BEGIN_NAMESPACE
namespace Ui {
class Widget;
}
QT_END_NAMESPACE

class Widget : public QWidget
{
    Q_OBJECT

public:
    Widget(QWidget *parent = nullptr);
    QUdpSocket *udpsocket, *udpsocket1;
    QString python_path, env_name, conda_path;
    QString loadLastEnv();
    QString getPoseMBPath();
    QString getPythonCodePath();
    QProcess *open_process;
    void send_dir();
    void saveLastEnv(const QString &envName);
    ~Widget();

private slots:
    void on_start_clicked();

    void on_terminate_clicked();

    void on_open_python_clicked();

    void on_open_MB_clicked();

    void on_env_confirm_clicked();

    void on_close_python_clicked();

private:
    Ui::Widget *ui;
};
#endif // WIDGET_H
