        import {workspace} from '../workspace.js';
        import {el} from '../dom.js';

        const page = {
  "title": "工位集液膜验收",
  "module": "洗车工位集水登记",
  "caption": "洗车工位集水登记",
  "detail": "集液额度随工位保留，未复核膜边的工位不得登记捕集凭据。",
  "path": "/wash_bays",
  "columns": [
    {
      "name": "code",
      "label": "编号"
    },
    {
      "name": "tarp",
      "label": "收集膜编号"
    },
    {
      "name": "rated_l",
      "label": "接液额度 L"
    },
    {
      "name": "rubber_intact",
      "label": "膜边复查完好"
    }
  ],
  "layout": "flip",
  "view": "grid",
  "actions": [
    {
      "name": "inspect_liner",
      "label": "签收膜边完好",
      "path": "/wash_bays/inspect-liner",
      "fields": [
        {
          "name": "bay",
          "label": "工位号",
          "kind": "text",
          "initial": "BAY-R"
        },
        {
          "name": "proof",
          "label": "膜边查验号",
          "kind": "text",
          "initial": "LINER-12"
        }
      ],
      "help": "复核纸本膜边编号。",
      "roles": [
        "reviewer"
      ],
      "success": "已写入"
    }
  ]
};

        export const {title} = page;
        export const key = "wash_bays";
        export async function render(root, role) {
          await workspace(root, role, page);

        }
