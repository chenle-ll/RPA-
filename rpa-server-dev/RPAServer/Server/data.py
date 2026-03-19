import json
import random
from datetime import datetime
import os

def main():
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 拼接文件路径
    input_file = os.path.join(script_dir, "projectData.json")
    output_dir = os.path.join(script_dir, "output")
    
    print(f"📁 脚本目录: {script_dir}")
    print(f"📄 输入文件: {input_file}")
    
    # 检查文件是否存在
    if not os.path.exists(input_file):
        print(f"❌ 文件不存在: {input_file}")
        print("📂 当前目录文件:")
        for file in os.listdir(script_dir):
            print(f"   - {file}")
        return
    
    # 读取数据
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 处理不同的数据结构
        if isinstance(data, list):
            original_data = data
        elif isinstance(data, dict):
            # 尝试常见的数据字段
            for key in ['data', 'items', 'locations']:
                if key in data and isinstance(data[key], list):
                    original_data = data[key]
                    break
            else:
                original_data = [data] if data else []
        
        print(f"✅ 成功读取 {len(original_data)} 条数据")
        
    except Exception as e:
        print(f"❌ 读取失败: {e}")
        return
    
    # 要排除的ID
    exclude_ids = {
        11578, 16127, 11570, 11572, 16191, 11571, 12465, 13644, 7882, 15095, 15096,
    16087, 16089, 11107, 11108, 11109, 11226, 11227, 11228, 11229, 11230, 11231,
    11232, 11307, 11309, 11472, 11474, 11680, 11760, 12431, 12166, 13556, 15310,
    7817, 8252, 8389, 8640, 10477, 10568, 10608, 10971, 10973, 11225, 12155,
    12165, 13435, 13500, 13617, 14566, 14650, 15055, 15364, 7615, 10723, 10912,
    11090, 11482, 12625, 12853, 12927, 14474, 14475, 15311, 15312, 15314, 15494,
    7825, 11850, 9613, 10483, 10484, 10493, 11187, 11188, 13722, 16230, 15267,
    7432, 10671, 11682, 13570, 15982, 15981, 13164, 13623, 15263, 13105, 16019,
    10670
    }
    
    # 过滤和处理数据
    filtered_data = []
    for item in original_data:
        if item.get('id') not in exclude_ids:
            # 添加随机字段
            item['weight'] = random.randint(1, 5)
            item['heat_intensity'] = round(random.uniform(0.1, 1.0), 2)
            item['processed_at'] = datetime.now().isoformat()
            
            # 添加颜色映射
            color_map = {1: "#6BFE72", 2: "#60EF5F", 3: "#50DD49", 4: "#B66D1E", 5: "#F52098"}
            item['color'] = color_map.get(item['weight'], "#50DD49")
            
            filtered_data.append(item)
    
    # 保存结果
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    output_file = os.path.join(output_dir, f"filtered_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    
    result = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "source": "projectData.json",
            "original_count": len(original_data),
            "filtered_count": len(filtered_data)
        },
        "data": filtered_data
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 处理完成!")
    print(f"📊 原始: {len(original_data)} → 过滤后: {len(filtered_data)}")
    print(f"💾 输出: {output_file}")

if __name__ == "__main__":
    main()
