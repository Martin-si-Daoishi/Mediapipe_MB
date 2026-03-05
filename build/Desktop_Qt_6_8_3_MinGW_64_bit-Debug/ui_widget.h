/********************************************************************************
** Form generated from reading UI file 'widget.ui'
**
** Created by: Qt User Interface Compiler version 6.8.3
**
** WARNING! All changes made in this file will be lost when recompiling UI file!
********************************************************************************/

#ifndef UI_WIDGET_H
#define UI_WIDGET_H

#include <QtCore/QVariant>
#include <QtWidgets/QApplication>
#include <QtWidgets/QComboBox>
#include <QtWidgets/QGridLayout>
#include <QtWidgets/QLabel>
#include <QtWidgets/QPushButton>
#include <QtWidgets/QSpacerItem>
#include <QtWidgets/QTextBrowser>
#include <QtWidgets/QWidget>

QT_BEGIN_NAMESPACE

class Ui_Widget
{
public:
    QWidget *widget;
    QGridLayout *gridLayout;
    QSpacerItem *verticalSpacer;
    QPushButton *terminate;
    QPushButton *open_python;
    QPushButton *close_python;
    QPushButton *open_MB;
    QPushButton *env_confirm;
    QSpacerItem *verticalSpacer_3;
    QPushButton *start;
    QTextBrowser *textBrowser;
    QSpacerItem *verticalSpacer_2;
    QLabel *label;
    QComboBox *env_comboBox;

    void setupUi(QWidget *Widget)
    {
        if (Widget->objectName().isEmpty())
            Widget->setObjectName("Widget");
        Widget->resize(800, 600);
        widget = new QWidget(Widget);
        widget->setObjectName("widget");
        widget->setGeometry(QRect(70, 70, 671, 451));
        gridLayout = new QGridLayout(widget);
        gridLayout->setObjectName("gridLayout");
        gridLayout->setContentsMargins(0, 0, 0, 0);
        verticalSpacer = new QSpacerItem(20, 40, QSizePolicy::Policy::Minimum, QSizePolicy::Policy::Expanding);

        gridLayout->addItem(verticalSpacer, 3, 1, 1, 1);

        terminate = new QPushButton(widget);
        terminate->setObjectName("terminate");

        gridLayout->addWidget(terminate, 2, 4, 1, 1);

        open_python = new QPushButton(widget);
        open_python->setObjectName("open_python");

        gridLayout->addWidget(open_python, 2, 0, 1, 1);

        close_python = new QPushButton(widget);
        close_python->setObjectName("close_python");

        gridLayout->addWidget(close_python, 6, 0, 1, 1);

        open_MB = new QPushButton(widget);
        open_MB->setObjectName("open_MB");

        gridLayout->addWidget(open_MB, 2, 1, 1, 2);

        env_confirm = new QPushButton(widget);
        env_confirm->setObjectName("env_confirm");

        gridLayout->addWidget(env_confirm, 0, 4, 1, 1);

        verticalSpacer_3 = new QSpacerItem(20, 40, QSizePolicy::Policy::Minimum, QSizePolicy::Policy::Expanding);

        gridLayout->addItem(verticalSpacer_3, 1, 1, 1, 1);

        start = new QPushButton(widget);
        start->setObjectName("start");

        gridLayout->addWidget(start, 2, 3, 1, 1);

        textBrowser = new QTextBrowser(widget);
        textBrowser->setObjectName("textBrowser");

        gridLayout->addWidget(textBrowser, 4, 0, 1, 5);

        verticalSpacer_2 = new QSpacerItem(20, 40, QSizePolicy::Policy::Minimum, QSizePolicy::Policy::Expanding);

        gridLayout->addItem(verticalSpacer_2, 5, 0, 1, 1);

        label = new QLabel(widget);
        label->setObjectName("label");
        label->setLineWidth(1);

        gridLayout->addWidget(label, 0, 0, 1, 1);

        env_comboBox = new QComboBox(widget);
        env_comboBox->setObjectName("env_comboBox");

        gridLayout->addWidget(env_comboBox, 0, 1, 1, 2);


        retranslateUi(Widget);

        QMetaObject::connectSlotsByName(Widget);
    } // setupUi

    void retranslateUi(QWidget *Widget)
    {
        Widget->setWindowTitle(QCoreApplication::translate("Widget", "Widget", nullptr));
        terminate->setText(QCoreApplication::translate("Widget", "\345\275\225\345\210\266\347\273\223\346\235\237", nullptr));
        open_python->setText(QCoreApplication::translate("Widget", "\345\274\200\345\247\213\345\212\250\344\275\234\346\215\225\346\215\211", nullptr));
        close_python->setText(QCoreApplication::translate("Widget", "\345\205\263\351\227\255\345\212\250\344\275\234\346\215\225\346\215\211", nullptr));
        open_MB->setText(QCoreApplication::translate("Widget", "\346\211\223\345\274\200Motion Builder", nullptr));
        env_confirm->setText(QCoreApplication::translate("Widget", "\347\241\256\345\256\232", nullptr));
        start->setText(QCoreApplication::translate("Widget", "\345\274\200\345\247\213\345\275\225\345\210\266", nullptr));
        label->setText(QCoreApplication::translate("Widget", "\351\200\211\346\213\251Python\350\277\220\350\241\214\347\216\257\345\242\203", nullptr));
    } // retranslateUi

};

namespace Ui {
    class Widget: public Ui_Widget {};
} // namespace Ui

QT_END_NAMESPACE

#endif // UI_WIDGET_H
