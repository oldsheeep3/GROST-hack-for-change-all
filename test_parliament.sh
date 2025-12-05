#!/bin/bash
# 国会発言リアルタイム要約システム - クイックテスト

echo "================================================"
echo "🎤 国会発言リアルタイム要約システム テスト"
echo "================================================"
echo ""

# テストセンテンス
sentences=(
    "政府といたしましては、少子化対策につきまして、喫緊の課題として認識しておりまして、子育て支援策の充実に向けて全力で取り組んでまいる所存でございます。"
    "令和六年度予算案におきましては、防衛費につきまして、GDP比二パーセントの達成に向けた増額を計上させていただいております。"
    "子育て支援は政府の重要な政策の一つでございます。"
    "この法案は、働き方改革の一環として、労働者の権利を保護し、より良い労働環境を実現するために必要不可欠であると考えております。"
)

echo "📝 テストセンテンス:"
for i in "${!sentences[@]}"; do
    echo "  $((i+1)). ${sentences[$i]:0:50}..."
done
echo ""

# サーバーが起動しているか確認
if ! curl -s http://localhost:8888/status > /dev/null 2>&1; then
    echo "❌ エラー: サーバーが起動していません"
    echo "   先に 'make web-debug' を実行してください"
    exit 1
fi

echo "✅ サーバー起動確認"
echo ""

# 各センテンスを送信
for i in "${!sentences[@]}"; do
    echo "📤 送信 $((i+1))/${#sentences[@]}: ${sentences[$i]:0:60}..."
    
    response=$(curl -s -X POST http://localhost:8888/send \
        -H "Content-Type: application/json" \
        -d "{\"text\":\"${sentences[$i]}\"}")
    
    status=$(echo "$response" | grep -o '"status":"[^"]*"' | cut -d'"' -f4)
    
    if [ "$status" = "success" ]; then
        echo "   ✅ 送信成功"
    else
        echo "   ❌ 送信失敗: $response"
    fi
    
    echo ""
    sleep 2
done

echo "================================================"
echo "✅ テスト完了"
echo "💡 ターミナルのログで要約結果を確認してください"
echo "================================================"
