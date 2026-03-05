#include "widget.h"
#include "ui_widget.h"
#include <QDir>
#include <QDebug>
#include <QSettings>
#include <QProcess>
#include <QDialog>
#include <QFileDialog>

Widget::Widget(QWidget *parent)
    : QWidget(parent)
    , ui(new Ui::Widget)
{
    ui->setupUi(this);
    this->setWindowTitle("半自动动作捕捉工具");
    udpsocket = new QUdpSocket(this);
    udpsocket1 = new QUdpSocket(this);
    udpsocket1->bind(QHostAddress::Any, 5007);
    ui->open_MB->setEnabled(true);
    ui->start->setEnabled(false);
    ui->terminate->setEnabled(false);
    open_process = new QProcess(this);
    QString username = qgetenv("USERNAME");
    conda_path = "C:/Users/" + username + "/anaconda3/envs";
    QDir envDir(conda_path);
    QStringList envs;
    if (envDir.exists()) {
        envs = envDir.entryList(QDir::Dirs | QDir::NoDotAndDotDot);
    }
    ui->env_comboBox->clear();
    ui->env_comboBox->addItems(envs);
    QString lastEnv = loadLastEnv();
    int index = ui->env_comboBox->findText(lastEnv);
    if (index >= 0) {
        ui->env_comboBox->setCurrentIndex(index);
    }
    env_name = ui->env_comboBox->currentText();
    python_path = conda_path + "/" + env_name + "/python.exe";
}

Widget::~Widget()
{
    if (open_process) {
        open_process->kill();
        open_process->waitForFinished();
        delete open_process;
    }
    delete ui;
}

void Widget::on_start_clicked()
{
    ui->terminate->setEnabled(true);
    QByteArray arry = "k";
    udpsocket->writeDatagram(arry, QHostAddress("127.0.0.1"), 5006);
}


void Widget::on_terminate_clicked()
{
    QByteArray arry = "t";
    udpsocket->writeDatagram(arry, QHostAddress("127.0.0.1"), 5006);
}


void Widget::on_open_python_clicked()
{
    ui->open_MB->setEnabled(true);
    if(!open_process)
    {
        open_process = new QProcess(this);
    }
    QString base_path = getPoseMBPath();
    open_process->setWorkingDirectory(base_path);
    open_process->start(python_path, QStringList() << "motionCapture.py");
    ui->textBrowser->insertPlainText("已尝试打开动作捕捉\n");
}


void Widget::on_open_MB_clicked()
{
    ui->start->setEnabled(true);
    connect(udpsocket1, &QUdpSocket::readyRead, this, &Widget::send_dir);
    QString codepath = getPythonCodePath();
    QString program = "C:/Program Files/Autodesk/MotionBuilder 2025/bin/x64/MotionBuilder.exe";

    QProcess *process = new QProcess(this);
    process->start(program, QStringList() << "-F" << codepath);

    // QString fbxFile = QFileDialog::getOpenFileName(
    //     nullptr,
    //     "选择 FBX 文件",
    //     "",
    //     "FBX Files (*.fbx)"
    //     );
    // connect(udpsocket1, &QUdpSocket::readyRead, this, [=](){
    //     ui->textBrowser->insertPlainText("已收到消息\n");
    //     QByteArray data;
    //     data.resize(int(udpsocket1->pendingDatagramSize()));
    //     udpsocket1->readDatagram(data.data(), data.size());
    //     if(data == "Done")
    //     {
    //         QByteArray arry = fbxFile.toUtf8();
    //         udpsocket->writeDatagram(arry, QHostAddress("127.0.0.1"), 5006);
    //         ui->textBrowser->insertPlainText("已发送文件位置\n");
    //     }
    // });
}


void Widget::on_env_confirm_clicked()
{
    saveLastEnv(ui->env_comboBox->currentText());
    env_name = ui->env_comboBox->currentText();
    python_path = conda_path + "/" + env_name + "/python.exe";
    ui->textBrowser->insertPlainText("已设置运行环境路径： " + python_path + "\n");
}

void Widget:: saveLastEnv(const QString &envName) {
    QSettings settings("Daoishi", "AutoMC");
    settings.setValue("last_env", envName);
}

// 读取用户上次选择的环境
QString Widget:: loadLastEnv() {
    QSettings settings("Daoishi", "AutoMC");
    return settings.value("last_env", "base").toString();  // 默认值 "base"
}

QString Widget::getPoseMBPath()
{
    QString appDir = QCoreApplication::applicationDirPath();
    qDebug() << "exe path:" << appDir;

    // 可能的相对路径集合
    QStringList candidatePaths = {
        appDir + "/../../../Pose_MB",  // 开发阶段 Debug/Release
        appDir + "/../Pose_MB",        // 打包后 exe 在 Record_controller/release/
        appDir + "/Pose_MB"            // 打包后 exe 在 Record_controller/
    };

    for (const QString &p : candidatePaths) {
        QDir dir(p);
        if (dir.exists()) {
            ui->textBrowser->insertPlainText("找到 Pose_MB: " + dir.absolutePath() + "\n");
            return dir.absolutePath();
        }
    }
    ui->textBrowser->insertPlainText("根本不行\n");
    return "C:/Users/hongs/Desktop/forQT/Record_controller/Pose_MB"; // 没找到
}

QString Widget::getPythonCodePath()
{
    QString appDir = QCoreApplication::applicationDirPath();
    qDebug() << "exe path:" << appDir;

    // 可能的相对路径集合
    QStringList candidatePaths = {
        appDir + "/../../Output1.py",  // 开发阶段 Debug/Release
        appDir + "/../Output1.py",        // 打包后 exe 在 Record_controller/release/
        appDir + "/Output1.py"            // 打包后 exe 在 Record_controller/
    };

    for (const QString &p : candidatePaths) {
        QDir dir(p);
        if (dir.exists()) {
            ui->textBrowser->insertPlainText("找到 Output1.py: " + dir.absolutePath() + "\n");
            return dir.absolutePath();
        }
    }
    ui->textBrowser->insertPlainText("根本不行\n");
    return "C:/Users/hongs/Desktop/forQT/Record_controller/Output1.py"; // 没找到
}

void Widget::send_dir()
{
    QString fbxFile = QFileDialog::getOpenFileName(
        nullptr,
        "选择 FBX 文件",
        "",
        "FBX Files (*.fbx)"
        );
    ui->textBrowser->insertPlainText("已收到消息\n");
    QByteArray data;
    data.resize(int(udpsocket1->pendingDatagramSize()));
    udpsocket1->readDatagram(data.data(), data.size());
    if(data == "Done")
    {
        QByteArray arry = fbxFile.toUtf8();
        udpsocket->writeDatagram(arry, QHostAddress("127.0.0.1"), 5006);
        ui->textBrowser->insertPlainText("已发送文件位置\n");
        disconnect(udpsocket1, &QUdpSocket::readyRead, this, &Widget::send_dir);
    }
}


void Widget::on_close_python_clicked()
{
    if (open_process && open_process->state() == QProcess::Running) {
        open_process->terminate();
        if (!open_process->waitForFinished(500)) {
            open_process->kill();
            open_process->waitForFinished();
        }
    }
}

