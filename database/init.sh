#!/bin/bash

echo "初始化交通可视化系统数据库..."
echo ""

# 设置数据库连接信息（请根据实际情况修改）
DB_USER="root"
DB_PASSWORD="cannotDescr1be"
DB_NAME="traffic_visualization"

# 如果提供了密码参数
if [ ! -z "$1" ]; then
    DB_PASSWORD="$1"
fi

echo "正在创建数据库和表结构..."
if [ -z "$DB_PASSWORD" ]; then
    mysql -u "$DB_USER" < schema.sql
else
    mysql -u "$DB_USER" -p"$DB_PASSWORD" < schema.sql
fi

if [ $? -ne 0 ]; then
    echo "错误: 数据库初始化失败，请检查MySQL连接信息"
    exit 1
fi

echo "正在创建索引..."
if [ -z "$DB_PASSWORD" ]; then
    mysql -u "$DB_USER" "$DB_NAME" < index.sql
else
    mysql -u "$DB_USER" -p"$DB_PASSWORD" "$DB_NAME" < index.sql
fi

if [ $? -ne 0 ]; then
    echo "警告: 索引创建失败，某些索引可能已存在"
fi

echo "正在创建视图..."
if [ -z "$DB_PASSWORD" ]; then
    mysql -u "$DB_USER" "$DB_NAME" < views.sql
else
    mysql -u "$DB_USER" -p"$DB_PASSWORD" "$DB_NAME" < views.sql
fi

if [ $? -ne 0 ]; then
    echo "警告: 视图创建失败，某些视图可能已存在"
fi

echo ""
echo "数据库初始化完成！"
echo "数据库名: $DB_NAME"
echo ""

