from federpy.federpy import FederPy
import pandas as pd
# from IPython import display


def main():
    # index file built by hnswlib or faiss.
    hnswSource = 'hnswlib'
    hnswIndexFile = 'https://assets.zilliz.com/hnswlib_hnsw_voc_17k_1f1dfd63a9.index'

    # this csv includes 17,000+ items，each only includes its filename.
    namesFile = "https://assets.zilliz.com/voc_names_4cee9440b1.csv"

    namesCsv = pd.read_csv(namesFile)
    imageUrls = ["https://assets.zilliz.com/voc2012/JPEGImages/%s" % row['name'] for index, row in namesCsv.iterrows()]

    # FederPy 초기화
    hnswViewParams = {
        "width": 1200,
        "height": 800,
        "mediaType": "image",
        "mediaUrls": imageUrls,
        "canvasScale": 5
    }
    federpy_hnsw = FederPy(hnswIndexFile, hnswSource, **hnswViewParams)

    # federpy_hnsw.overview()
    # federpy_hnsw.setSearchParams({"k": 6, "ef": 8}).searchById(15621)

    # Get the HTML content and save to file
    overview_html = federpy_hnsw.overview()
    search_html = federpy_hnsw.setSearchParams({"k": 6, "ef": 8}).searchById(15621)

    # # Save to HTML files
    # with open('hnsw_overview.html', 'w') as f:
    #     f.write(overview_html.data)
    #
    # with open('hnsw_search.html', 'w') as f:
    #     f.write(search_html.data)
    #
    # print("HTML files saved: hnsw_overview.html, hnsw_search.html")



if __name__ == "__main__":
    main()
